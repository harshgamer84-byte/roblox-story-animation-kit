import React, { useCallback, useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { TransformControls } from 'three/addons/controls/TransformControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import {
  Camera,
  ChevronDown,
  ChevronUp,
  Crosshair,
  Download,
  Eye,
  EyeOff,
  Film,
  Flame,
  Frame,
  Grid3x3,
  LayoutGrid,
  Maximize2,
  MousePointer2,
  Move,
  Pause,
  Play,
  Redo2,
  RotateCcw,
  RotateCw,
  Save,
  Sliders,
  Sparkles,
  Sun,
  Trash2,
  Undo2,
  Upload,
  User,
  X,
} from 'lucide-react';
import type {
  AudioTrackLaneId,
  BlenderLibraryAsset,
  CustomBoneOffsets,
  CustomPosePreset,
  EnvironmentDioramaId,
  ExpressionId,
  GizmoMode,
  LightingPresetId,
  ModularPropId,
  PoseMotionId,
  RobloxCharacterAsset,
  SceneObject,
  StageLightingSettings,
  StageState,
  TimelineProject,
  Vec3Tuple,
  VfxTypeId,
} from '../types/studio';
import {
  evaluateLipSyncAtTime,
  MultiTrackAudioRuntime,
  type LoadedAudioTrackData,
} from '../utils/audioLipSyncEngine';
import {
  createDefaultLightingSettings,
  LIGHTING_RIG_PRESETS,
  resolveEffectiveLightingRig,
} from '../utils/studioLogic';
import {
  computeNaturalBlinkAmount,
  computeNextSpawnPosition,
  createCustomPosePreset,
  MODULAR_PROP_CATALOG,
  resetCharacterPosePatch,
} from '../utils/sceneEditorLogic';
import {
  captureCameraShotAtPlayhead,
  evaluateCameraAtTime,
  evaluateCaptionAtTime,
  evaluateCharacterAtTime,
  evaluateLightingAtTime,
  evaluateVfxAtTime,
  stepFrames,
  upsertCharacterKeyframeAtPlayhead,
} from '../utils/timelineEngine';
import {
  ASPECT_RATIO_PRESETS,
  type AspectRatioPreset,
} from '../utils/videoExportEngine';
import { createContactShadowTexture, drawRobloxFaceCanvas } from '../three/proceduralTextures';
import {
  buildEnvironmentDiorama,
  buildRobloxCharacterRig,
  buildVolumetricGodRays,
  type ArticulatedRobloxRig,
  type BuiltDiorama,
} from '../three/robloxBuilders';
import {
  buildGlbSceneObject,
  buildModularProp,
  getGlbBuffer,
  storeGlbBuffer,
} from '../three/modularProps';
import {
  createCloudGlbSceneObject,
  fetchBlenderModelBuffer,
} from '../utils/blenderLibraryLogic';
import {
  deriveActiveWorkflowStep,
  WORKFLOW_STEPS,
  WORKSPACE_LAYOUT_PRESETS,
  type WorkflowStepId,
  type WorkspaceLayoutPresetId,
} from '../utils/studioErgonomics';
import { buildProceduralAssetGroup } from '../three/proceduralAssetBuilder';
import {
  buildSynthesizedAudioTrack,
  decodeBase64AudioToTrack,
  PROCEDURAL_AUDIO_PRESETS,
  type ProceduralAudioPresetId,
} from '../utils/proceduralAudioSynth';
import { BlenderLibraryBrowser } from './BlenderLibraryBrowser';
import { CinemaTimeline } from './CinemaTimeline';
import { SceneOutliner } from './SceneOutliner';
import { StudioTooltip } from './StudioTooltip';
import {
  VideoExportModal,
  type DeterministicFrameRenderRequest,
} from './VideoExportModal';
import { ViewportFramingOverlay } from './ViewportFramingOverlay';

export interface StageCommandBridge {
  setAspectPreset: (preset: AspectRatioPreset) => void;
  toggleSafeZones: () => void;
  openImportGlb: () => void;
  openBlenderLibrary: () => void;
  openVideoExport: () => void;
  insertCameraKeyframe: () => void;
  applyWorkspaceLayout: (preset: WorkspaceLayoutPresetId) => void;
  toggleTimeline: () => void;
  togglePlay: () => void;
  toggleGodRays: () => void;
  focusSelected: () => void;
  spawnFirstCharacter: () => void;
  startAnimaticPlayback: (options?: {
    aspectPreset?: AspectRatioPreset;
    expandTimeline?: boolean;
  }) => void;
  captureCleanFrameDataUrl: (width?: number, height?: number, timeSec?: number) => string | null;
  synthesizeAudioPreset: (presetId: ProceduralAudioPresetId) => void;
  generateAiVoiceover: () => Promise<boolean>;
}

interface RobloxStage3DProps {
  characters: RobloxCharacterAsset[];
  stageState: StageState;
  timeline: TimelineProject;
  customPoses: CustomPosePreset[];
  canUndo: boolean;
  canRedo: boolean;
  episodeTitle?: string;
  channelHandle?: string;
  commandBridgeRef?: React.MutableRefObject<StageCommandBridge | null>;
  onOpenAssetForge?: () => void;
  onOpenThumbnailMaker?: () => void;
  onUpdateStage: (patch: Partial<StageState>, options?: { recordHistory?: boolean }) => void;
  onUpdateTimeline: (next: TimelineProject) => void;
  onAddSceneObject: (obj: SceneObject) => void;
  onUpdateSceneObject: (
    id: string,
    patch: Partial<SceneObject>,
    options?: { recordHistory?: boolean; replaceBones?: boolean }
  ) => void;
  onCommitHistorySnapshot: (preDragSnapshot: StageState) => void;
  onSaveCustomPose: (preset: CustomPosePreset) => void;
  onDeleteCustomPose: (poseId: string) => void;
  onDuplicateSceneObject: (id: string) => void;
  onDeleteSceneObject: (id: string) => void;
  onUndo: () => void;
  onRedo: () => void;
  onExportLua: () => void;
  onNotify: (message: string) => void;
}

const CAMERA_PRESETS: Record<
  StageState['cameraPreset'],
  { label: string; pos: [number, number, number]; target: [number, number, number] }
> = {
  hero: { label: 'Hero 3/4', pos: [0.35, 2.55, 6.2], target: [0, 1.32, 0] },
  closeup: { label: 'Face Close-Up', pos: [-0.85, 2.58, 2.35], target: [-1.1, 2.32, 0.1] },
  low_angle: { label: 'Low Dramatic', pos: [-2.85, 1.05, 4.6], target: [0, 1.65, 0] },
  orbit_wide: { label: 'Wide Diorama', pos: [5.8, 3.6, 7.6], target: [0, 1.3, -0.5] },
};

const EXPRESSION_OPTIONS: Array<{ id: ExpressionId; label: string }> = [
  { id: 'warm_smile', label: 'Warm Smile' },
  { id: 'neutral', label: 'Neutral' },
  { id: 'determined', label: 'Determined' },
  { id: 'smirk', label: 'Smirk' },
  { id: 'furious', label: 'Furious' },
  { id: 'shocked', label: 'Shocked' },
  { id: 'terrified', label: 'Terrified' },
  { id: 'sad_crying', label: 'Crying' },
  { id: 'deadpan', label: 'Deadpan' },
  { id: 'shiver_cold', label: 'Shiver Cold' },
];

const POSE_OPTIONS: Array<{ id: PoseMotionId; label: string }> = [
  { id: 'idle_breath', label: 'Idle Breath' },
  { id: 'walk_cycle', label: 'Walk Cycle' },
  { id: 'dramatic_turn', label: 'Dramatic Turn' },
  { id: 'sprint_chase', label: 'Sprint Chase' },
  { id: 'knockback_fall', label: 'Knockback Fall' },
  { id: 'victory_fist', label: 'Power Fist' },
  { id: 'fear_recoil', label: 'Fear Recoil' },
];

const VFX_OPTIONS: Array<{ id: VfxTypeId; label: string }> = [
  { id: 'none', label: 'None' },
  { id: 'fire_embers', label: 'Fire & Embers' },
  { id: 'water_splash', label: 'Water Splash' },
  { id: 'rock_shatter', label: 'Rock Shatter' },
  { id: 'gas_smoke', label: 'Gas / Smoke' },
  { id: 'charring_burn', label: 'Charring Burn' },
  { id: 'bobbing_water', label: 'Bobbing Water' },
  { id: 'rain_storm', label: 'Rain Storm' },
];

const DIORAMA_OPTIONS: Array<{ id: EnvironmentDioramaId; label: string }> = [
  { id: 'wet_alley', label: 'Wet Alley' },
  { id: 'magma_arena', label: 'Magma Arena' },
  { id: 'storm_pier', label: 'Storm Pier' },
  { id: 'stone_courtyard', label: 'Courtyard' },
  { id: 'arctic_pine_forest', label: 'Arctic Pine Forest' },
  { id: 'suburban_town_street', label: 'Suburban Town' },
  { id: 'wooden_interior_room', label: 'Timber Interior' },
];

// Scratch math objects at module scope (zero GC inside animation loop)
const _scratchObj = new THREE.Object3D();
const _scratchColorA = new THREE.Color();
const _scratchColorB = new THREE.Color();
const _scratchPos = new THREE.Vector3();
const _scratchTarget = new THREE.Vector3();
const _raycaster = new THREE.Raycaster();
const _pointerNdc = new THREE.Vector2();
const _focusBox = new THREE.Box3();
const _focusCenter = new THREE.Vector3();
const _focusSize = new THREE.Vector3();

interface ParticleDatum {
  x: number;
  y: number;
  z: number;
  vx: number;
  vy: number;
  vz: number;
  age: number;
  life: number;
  scale: number;
  rotSpeed: number;
}

interface ManagedSceneNode {
  id: string;
  kind: SceneObject['kind'];
  assetId: string;
  specSignature?: string;
  group: THREE.Group;
  rig?: ArticulatedRobloxRig;
  lastFaceKey?: string;
  disposeContent: () => void;
  glbLoaded?: boolean;
  glbLoading?: boolean;
}

function getCharacterSpecSignature(spec: RobloxCharacterAsset): string {
  return [
    spec.skinHex,
    spec.torsoHex,
    spec.accentHex,
    spec.legsHex,
    spec.hairHex,
    spec.hairStyle,
    spec.accessory,
    spec.irisHex ?? '',
    spec.browHex ?? '',
    spec.facialHair ?? 'none',
    spec.maskStyle ?? 'none',
  ].join('|');
}

function tagSubtreeWithObjectId(root: THREE.Object3D, id: string) {
  root.userData.sceneObjectId = id;
  root.traverse((child) => {
    child.userData.sceneObjectId = id;
  });
}

function findSceneObjectId(obj: THREE.Object3D | null): string | null {
  let curr: THREE.Object3D | null = obj;
  while (curr) {
    if (typeof curr.userData?.sceneObjectId === 'string') {
      return curr.userData.sceneObjectId;
    }
    curr = curr.parent;
  }
  return null;
}

export const RobloxStage3D: React.FC<RobloxStage3DProps> = ({
  characters,
  stageState,
  timeline,
  customPoses,
  canUndo,
  canRedo,
  episodeTitle,
  channelHandle,
  commandBridgeRef,
  onOpenAssetForge,
  onOpenThumbnailMaker,
  onUpdateStage,
  onUpdateTimeline,
  onAddSceneObject,
  onUpdateSceneObject,
  onCommitHistorySnapshot,
  onSaveCustomPose,
  onDeleteCustomPose,
  onDuplicateSceneObject,
  onDeleteSceneObject,
  onUndo,
  onRedo,
  onExportLua,
  onNotify,
}) => {
  const [isGeneratingVoiceover, setIsGeneratingVoiceover] = useState(false);
  const [activeWorkspaceLayout, setActiveWorkspaceLayout] =
    useState<WorkspaceLayoutPresetId | null>(null);
  const mountRef = useRef<HTMLDivElement | null>(null);
  const glbInputRef = useRef<HTMLInputElement | null>(null);
  const preDragSnapshotRef = useRef<StageState | null>(null);

  const [outlinerOpen, setOutlinerOpen] = useState<boolean>(() =>
    typeof window !== 'undefined' ? window.innerWidth >= 768 : true
  );
  useEffect(() => {
    const mq = window.matchMedia('(max-width: 767px)');
    const onChange = (e: MediaQueryListEvent) => {
      if (e.matches) setOutlinerOpen(false);
    };
    mq.addEventListener('change', onChange);
    return () => mq.removeEventListener('change', onChange);
  }, []);
  const [dockOpen, setDockOpen] = useState(true);
  const [timelineExpanded, setTimelineExpanded] = useState(false);
  const [timelinePlaying, setTimelinePlaying] = useState(false);
  const [aspectPreset, setAspectPreset] = useState<AspectRatioPreset>('free');
  const [showThirdsGrid, setShowThirdsGrid] = useState(false);
  const [showSafeZones, setShowSafeZones] = useState(false);
  const [burnInCaptions, setBurnInCaptions] = useState(true);
  const [videoExportOpen, setVideoExportOpen] = useState(false);
  const [dockTab, setDockTab] = useState<'cast' | 'lighting' | 'motion' | 'vfx' | 'camera'>(
    'lighting'
  );
  const [poseEditorOpen, setPoseEditorOpen] = useState(false);
  const [blenderLibraryOpen, setBlenderLibraryOpen] = useState(false);
  const [customPoseName, setCustomPoseName] = useState('');
  const [webglLost, setWebglLost] = useState(false);
  const [isSoftwareGlRuntime, setIsSoftwareGlRuntime] = useState(false);
  const [dragHovering, setDragHovering] = useState(false);
  const [loadedAudioTracks, setLoadedAudioTracks] = useState<
    Partial<Record<AudioTrackLaneId, LoadedAudioTrackData>>
  >({});

  const audioRuntimeRef = useRef<MultiTrackAudioRuntime | null>(null);
  const getAudioRuntime = useCallback(() => {
    if (!audioRuntimeRef.current) {
      audioRuntimeRef.current = new MultiTrackAudioRuntime();
    }
    return audioRuntimeRef.current;
  }, []);

  useEffect(() => {
    return () => {
      audioRuntimeRef.current?.dispose();
      audioRuntimeRef.current = null;
    };
  }, []);

  const loadedAudioTracksRef = useRef(loadedAudioTracks);
  loadedAudioTracksRef.current = loadedAudioTracks;

  const stageStateRef = useRef(stageState);
  stageStateRef.current = stageState;

  const timelineRef = useRef(timeline);
  timelineRef.current = timeline;

  const timelinePlayingRef = useRef(timelinePlaying);
  timelinePlayingRef.current = timelinePlaying;

  const liveTimeSecRef = useRef(timeline.currentTimeSec);
  const timelineCameraOverrideRef = useRef(false);

  // Keep liveTimeSecRef aligned when external scrubs/loads update timeline.currentTimeSec
  useEffect(() => {
    if (!timelinePlaying) {
      liveTimeSecRef.current = timeline.currentTimeSec;
    }
  }, [timeline.currentTimeSec, timelinePlaying]);

  const charactersRef = useRef(characters);
  charactersRef.current = characters;

  const callbacksRef = useRef({
    onUpdateStage,
    onUpdateTimeline,
    onUpdateSceneObject,
    onDeleteSceneObject,
    onUndo,
    onRedo,
    onNotify,
  });
  callbacksRef.current = {
    onUpdateStage,
    onUpdateTimeline,
    onUpdateSceneObject,
    onDeleteSceneObject,
    onUndo,
    onRedo,
    onNotify,
  };

  const cameraGoalRef = useRef<{
    pos: THREE.Vector3;
    target: THREE.Vector3;
    active: boolean;
  }>({
    pos: new THREE.Vector3(...CAMERA_PRESETS[stageState.cameraPreset].pos),
    target: new THREE.Vector3(...CAMERA_PRESETS[stageState.cameraPreset].target),
    active: false,
  });

  const exportShotRef = useRef<(() => void) | null>(null);
  const focusSelectedRef = useRef<(() => void) | null>(null);
  const getViewportCameraRef = useRef<
    (() => { pos: Vec3Tuple; target: Vec3Tuple; fov: number }) | null
  >(null);
  const isExportingRef = useRef(false);
  const beginExportSessionRef = useRef<((width: number, height: number) => boolean) | null>(null);
  const renderExportFrameRef = useRef<((req: DeterministicFrameRenderRequest) => void) | null>(null);
  const endExportSessionRef = useRef<(() => void) | null>(null);
  const isGizmoDraggingRef = useRef(false);

  // Trigger smooth camera preset glide when user changes preset (Face Close-Up frames selected actor's head cleanly)
  useEffect(() => {
    const preset = CAMERA_PRESETS[stageState.cameraPreset];
    if (stageState.cameraPreset === 'closeup') {
      const objs = stageStateRef.current.sceneObjects;
      const targetChar =
        objs.find((o) => o.id === stageStateRef.current.selectedObjectId && o.kind === 'character') ??
        objs.find((o) => o.kind === 'character');
      if (targetChar) {
        const yaw = targetChar.rotation[1] + 0.22; // Slight cinematic 3/4 portrait angle
        const dist = 2.65;
        const headY = targetChar.position[1] + 2.75 * (targetChar.scale[1] || 1);
        cameraGoalRef.current.target.set(targetChar.position[0], headY - 0.12, targetChar.position[2]);
        cameraGoalRef.current.pos.set(
          targetChar.position[0] + Math.sin(yaw) * dist,
          headY + 0.16,
          targetChar.position[2] + Math.cos(yaw) * dist
        );
        cameraGoalRef.current.active = true;
        return;
      }
    }
    cameraGoalRef.current.pos.set(...preset.pos);
    cameraGoalRef.current.target.set(...preset.target);
    cameraGoalRef.current.active = true;
  }, [stageState.cameraPreset]);

  const handleImportGlbFiles = useCallback(
    async (files: FileList | File[]) => {
      const list = Array.from(files);
      let importedCount = 0;
      for (const file of list) {
        const lower = file.name.toLowerCase();
        if (!lower.endsWith('.glb') && !lower.endsWith('.gltf')) {
          callbacksRef.current.onNotify(
            `Skipped "${file.name}": only .glb and .gltf 3D models are supported.`
          );
          continue;
        }
        try {
          const buffer = await file.arrayBuffer();
          const assetId = `glb-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`;
          storeGlbBuffer(assetId, buffer);
          const cleanName = file.name.replace(/\.(glb|gltf)$/i, '');
          const pos = computeNextSpawnPosition(stageStateRef.current.sceneObjects);
          const newObj: SceneObject = {
            id: `obj-${assetId}`,
            name: cleanName,
            kind: 'glb',
            assetId,
            position: pos,
            rotation: [0, 0, 0],
            scale: [1, 1, 1],
            visible: true,
            locked: false,
            fileName: file.name,
          };
          onAddSceneObject(newObj);
          importedCount++;
        } catch {
          callbacksRef.current.onNotify(`Failed to read "${file.name}".`);
        }
      }
      if (importedCount > 0) {
        callbacksRef.current.onNotify(
          `Imported ${importedCount} custom 3D model${importedCount > 1 ? 's' : ''} onto stage (auto-grounded to y = 0).`
        );
      }
    },
    [onAddSceneObject]
  );

  const handleSpawnBlenderAsset = useCallback(
    (asset: BlenderLibraryAsset) => {
      const newObj = createCloudGlbSceneObject(asset, stageStateRef.current.sceneObjects);
      onAddSceneObject(newObj);
      callbacksRef.current.onNotify(
        `Spawned "${asset.name}" from Blender 3D Library onto stage.`
      );
    },
    [onAddSceneObject]
  );

  const startTimelineAudioAt = useCallback(
    (timeSec: number, tlOverride?: TimelineProject) => {
      const tl = tlOverride ?? timelineRef.current;
      const runtime = getAudioRuntime();
      const hasWindVfx =
        stageStateRef.current.vfx === 'rain_storm' ||
        stageStateRef.current.vfx === 'gas_smoke' ||
        tl.vfxClips.some((v) => v.vfxType === 'rain_storm' || v.vfxType === 'gas_smoke');
      runtime.startPlayback(
        timeSec,
        tl.durationSec,
        tl.audioTracks,
        tl.deadSilenceZones,
        hasWindVfx
      );
    },
    [getAudioRuntime]
  );

  // Sync Web Audio playback cleanly with timelinePlaying & timelineMode
  useEffect(() => {
    if (timelinePlaying && timeline.timelineMode && !videoExportOpen) {
      startTimelineAudioAt(liveTimeSecRef.current);
    } else {
      audioRuntimeRef.current?.stopPlayback();
    }
  }, [timelinePlaying, timeline.timelineMode, videoExportOpen, startTimelineAudioAt]);

  // Live gain update when volume, mute, or solo changes during playback
  useEffect(() => {
    if (timelinePlaying && timeline.timelineMode) {
      audioRuntimeRef.current?.updateLiveGains(
        liveTimeSecRef.current,
        timeline.audioTracks,
        timeline.deadSilenceZones
      );
    }
  }, [
    timelinePlaying,
    timeline.timelineMode,
    timeline.audioTracks.voiceover.volume,
    timeline.audioTracks.voiceover.muted,
    timeline.audioTracks.voiceover.solo,
    timeline.audioTracks.bgm.volume,
    timeline.audioTracks.bgm.muted,
    timeline.audioTracks.bgm.solo,
    timeline.audioTracks.sfx.volume,
    timeline.audioTracks.sfx.muted,
    timeline.audioTracks.sfx.solo,
  ]);

  // Re-schedule exact Dead Silence Cutouts or audio offsets if edited mid-playback
  useEffect(() => {
    if (timelinePlaying && timeline.timelineMode && !videoExportOpen) {
      startTimelineAudioAt(liveTimeSecRef.current);
    }
  }, [
    timeline.deadSilenceZones,
    timeline.audioTracks.voiceover.offsetSec,
    timeline.audioTracks.bgm.offsetSec,
    timeline.audioTracks.sfx.offsetSec,
    timelinePlaying,
    timeline.timelineMode,
    videoExportOpen,
    startTimelineAudioAt,
  ]);

  const handleUploadAudioTrack = useCallback(
    async (laneId: AudioTrackLaneId, file: File) => {
      try {
        const runtime = getAudioRuntime();
        const decoded = await runtime.decodeAndStoreTrack(laneId, file);
        setLoadedAudioTracks(runtime.getAllLoadedTracks());

        const tl = timelineRef.current;
        const firstChar = stageStateRef.current.sceneObjects.find((o) => o.kind === 'character');
        const currentCfg = tl.audioTracks[laneId];
        const nextTl: TimelineProject = {
          ...tl,
          timelineMode: true,
          audioTracks: {
            ...tl.audioTracks,
            [laneId]: {
              ...currentCfg,
              fileName: decoded.fileName,
              durationSec: Number(decoded.envelope.durationSec.toFixed(2)),
              ...(laneId === 'voiceover' && !currentCfg.lipSyncTargetObjectId && firstChar
                ? { lipSyncTargetObjectId: firstChar.id }
                : {}),
            },
          },
        };
        callbacksRef.current.onUpdateTimeline(nextTl);

        if (timelinePlayingRef.current) {
          startTimelineAudioAt(liveTimeSecRef.current, nextTl);
        }

        const lipSyncNote =
          laneId === 'voiceover'
            ? ` RMS lip-sync envelope ready (${decoded.envelope.mouthOpen.length} frames).`
            : '';
        callbacksRef.current.onNotify(
          `Loaded "${decoded.fileName}" (${decoded.envelope.durationSec.toFixed(1)}s) on ${currentCfg.label}.${lipSyncNote}`
        );
      } catch (err) {
        callbacksRef.current.onNotify(
          err instanceof Error
            ? `Audio decode failed for "${file.name}": ${err.message}`
            : `Unable to decode "${file.name}". Use a valid .wav, .mp3, or .ogg file.`
        );
      }
    },
    [getAudioRuntime, startTimelineAudioAt]
  );

  const handleClearAudioTrack = useCallback(
    (laneId: AudioTrackLaneId) => {
      const runtime = getAudioRuntime();
      runtime.clearTrack(laneId);
      setLoadedAudioTracks(runtime.getAllLoadedTracks());
      const tl = timelineRef.current;
      callbacksRef.current.onUpdateTimeline({
        ...tl,
        audioTracks: {
          ...tl.audioTracks,
          [laneId]: {
            ...tl.audioTracks[laneId],
            fileName: null,
            durationSec: 0,
            offsetSec: 0,
          },
        },
      });
      callbacksRef.current.onNotify(`Cleared ${tl.audioTracks[laneId].label} audio track.`);
    },
    [getAudioRuntime]
  );

  const handleSynthesizeAudioPreset = useCallback(
    (presetId: ProceduralAudioPresetId) => {
      const preset = PROCEDURAL_AUDIO_PRESETS.find((p) => p.id === presetId);
      if (!preset) return;
      const runtime = getAudioRuntime();
      const ctx = runtime.getAudioContext();
      if (!ctx) {
        callbacksRef.current.onNotify('Web Audio API is unavailable in this browser.');
        return;
      }
      const tl = timelineRef.current;
      const targetDur = preset.laneId === 'bgm' ? Math.min(45, Math.max(12, tl.durationSec)) : preset.durationSec;
      const trackData = buildSynthesizedAudioTrack(preset, ctx, targetDur);
      runtime.storeLoadedTrack(trackData);
      setLoadedAudioTracks(runtime.getAllLoadedTracks());

      const laneCfg = tl.audioTracks[preset.laneId];
      const nextTl: TimelineProject = {
        ...tl,
        timelineMode: true,
        audioTracks: {
          ...tl.audioTracks,
          [preset.laneId]: {
            ...laneCfg,
            fileName: trackData.fileName,
            durationSec: Number(trackData.envelope.durationSec.toFixed(2)),
            offsetSec: preset.laneId === 'sfx' ? Number(liveTimeSecRef.current.toFixed(2)) : 0,
          },
        },
      };
      callbacksRef.current.onUpdateTimeline(nextTl);
      if (timelinePlayingRef.current) {
        startTimelineAudioAt(liveTimeSecRef.current, nextTl);
      }
      callbacksRef.current.onNotify(
        `Synthesized "${preset.label}" (${trackData.envelope.durationSec.toFixed(1)}s) onto ${laneCfg.label} lane.`
      );
    },
    [getAudioRuntime, startTimelineAudioAt]
  );

  const handleGenerateAiVoiceover = useCallback(async (): Promise<boolean> => {
    const tl = timelineRef.current;
    const cues = [...tl.captionCues]
      .filter((c) => c.text.trim().length > 0)
      .sort((a, b) => a.startSec - b.startSec);

    if (cues.length === 0) {
      callbacksRef.current.onNotify(
        'Add at least one caption cue or Auto-Stage a script before generating AI Voiceover.'
      );
      return false;
    }

    setIsGeneratingVoiceover(true);
    try {
      const resp = await fetch('/api/ai/generate-voiceover', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          lines: cues.map((c) => ({
            speaker: c.speaker || 'Narrator',
            text: c.text,
            style: c.chapterBadge
              ? `Dramatic Roblox Shorts actor (${c.chapterBadge})`
              : 'Dramatic cinematic Roblox Shorts voice actor',
          })),
        }),
      });
      const payload = (await resp.json().catch(() => ({}))) as {
        audioBase64?: string;
        model?: string;
        speakers?: Array<{ speaker: string; voice: string }>;
        error?: string;
      };

      if (!resp.ok || !payload.audioBase64) {
        callbacksRef.current.onNotify(
          payload.error || 'AI Voiceover synthesis failed — check Gemini API key/quota in Settings.'
        );
        return false;
      }

      const runtime = getAudioRuntime();
      const ctx = runtime.getAudioContext();
      if (!ctx) {
        callbacksRef.current.onNotify('Web Audio API unavailable to decode generated voiceover.');
        return false;
      }

      const trackData = await decodeBase64AudioToTrack(
        payload.audioBase64,
        'voiceover',
        `AI Voiceover (${payload.speakers?.length ?? 1} speaker${(payload.speakers?.length ?? 1) > 1 ? 's' : ''}).wav`,
        ctx
      );
      runtime.storeLoadedTrack(trackData);
      setLoadedAudioTracks(runtime.getAllLoadedTracks());

      const firstChar = stageStateRef.current.sceneObjects.find((o) => o.kind === 'character');
      const voCfg = tl.audioTracks.voiceover;
      const nextDuration = Math.max(
        tl.durationSec,
        Math.min(180, Math.ceil(trackData.envelope.durationSec + 1))
      );
      const nextTl: TimelineProject = {
        ...tl,
        timelineMode: true,
        durationSec: nextDuration,
        audioTracks: {
          ...tl.audioTracks,
          voiceover: {
            ...voCfg,
            fileName: trackData.fileName,
            durationSec: Number(trackData.envelope.durationSec.toFixed(2)),
            offsetSec: 0,
            lipSyncTargetObjectId: voCfg.lipSyncTargetObjectId ?? firstChar?.id ?? null,
          },
        },
      };
      callbacksRef.current.onUpdateTimeline(nextTl);
      if (timelinePlayingRef.current) {
        startTimelineAudioAt(liveTimeSecRef.current, nextTl);
      }
      callbacksRef.current.onNotify(
        `Generated multi-speaker AI Voiceover (${trackData.envelope.durationSec.toFixed(1)}s) & synced auto lip-sync!`
      );
      return true;
    } catch (err) {
      callbacksRef.current.onNotify(
        err instanceof Error ? `AI Voiceover error: ${err.message}` : 'AI Voiceover request failed.'
      );
      return false;
    } finally {
      setIsGeneratingVoiceover(false);
    }
  }, [getAudioRuntime, startTimelineAudioAt]);

  const handleScrubTimeline = useCallback(
    (timeSec: number, activateTimelineMode = true) => {
      const tl = timelineRef.current;
      const clamped = Math.max(0, Math.min(tl.durationSec, timeSec));
      liveTimeSecRef.current = clamped;
      timelineCameraOverrideRef.current = true;
      const nextTl: TimelineProject = {
        ...tl,
        currentTimeSec: clamped,
        timelineMode: activateTimelineMode ? true : tl.timelineMode,
      };
      callbacksRef.current.onUpdateTimeline(nextTl);
      if (timelinePlayingRef.current && nextTl.timelineMode) {
        startTimelineAudioAt(clamped, nextTl);
      }
    },
    [startTimelineAudioAt]
  );

  const handleToggleTimelinePlay = useCallback(() => {
    const tl = timelineRef.current;
    if (!tl.timelineMode) {
      timelineCameraOverrideRef.current = true;
      callbacksRef.current.onUpdateTimeline({ ...tl, timelineMode: true });
      setTimelinePlaying(true);
      return;
    }
    setTimelinePlaying((prev) => {
      const next = !prev;
      if (next) {
        timelineCameraOverrideRef.current = true;
      }
      return next;
    });
  }, []);

  const handleToggleTimelineExpanded = useCallback(() => {
    setTimelineExpanded((prev) => {
      const next = !prev;
      if (next) {
        setDockOpen(false);
      }
      return next;
    });
  }, []);

  // Editor & NLE Timeline Keyboard Shortcuts:
  // W/E/R/Q/X/F/Del/H + Ctrl+Z/Y + Space/Arrows/Shift+Arrows/Home/K/1-4/T
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target;
      const typing =
        target instanceof HTMLInputElement ||
        target instanceof HTMLTextAreaElement ||
        target instanceof HTMLSelectElement ||
        (target instanceof HTMLElement && target.isContentEditable);
      if (typing) return;

      const key = e.key.toLowerCase();
      const mod = e.ctrlKey || e.metaKey;

      if (mod && key === 'z' && !e.shiftKey) {
        e.preventDefault();
        callbacksRef.current.onUndo();
        return;
      }
      if ((mod && key === 'z' && e.shiftKey) || (mod && key === 'y')) {
        e.preventDefault();
        callbacksRef.current.onRedo();
        return;
      }
      if (mod) return;

      if (e.code === 'Space' || e.key === ' ') {
        e.preventDefault();
        handleToggleTimelinePlay();
        return;
      }
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault();
        const tl = timelineRef.current;
        const delta = (e.key === 'ArrowRight' ? 1 : -1) * (e.shiftKey ? 10 : 1);
        const nextSec = stepFrames(liveTimeSecRef.current, delta, tl.fps, tl.durationSec);
        setTimelinePlaying(false);
        handleScrubTimeline(nextSec, true);
        return;
      }
      if (e.key === 'Home') {
        e.preventDefault();
        setTimelinePlaying(false);
        handleScrubTimeline(0, true);
        return;
      }
      if (key === 't') {
        e.preventDefault();
        handleToggleTimelineExpanded();
        return;
      }
      if (key === 'k') {
        e.preventDefault();
        let nextTl = timelineRef.current;
        const cam = getViewportCameraRef.current?.();
        if (cam) {
          nextTl = captureCameraShotAtPlayhead(nextTl, cam).timeline;
        }
        const objs = stageStateRef.current.sceneObjects;
        const targetActor =
          objs.find(
            (o) => o.id === stageStateRef.current.selectedObjectId && o.kind === 'character'
          ) ?? objs.find((o) => o.kind === 'character');
        if (targetActor) {
          nextTl = upsertCharacterKeyframeAtPlayhead(nextTl, targetActor).timeline;
        }
        callbacksRef.current.onUpdateTimeline({ ...nextTl, timelineMode: true });
        callbacksRef.current.onNotify(
          `Keyframed Camera${targetActor ? ` + ${targetActor.name.split('(')[0].trim()}` : ''} at ${nextTl.currentTimeSec.toFixed(2)}s (K).`
        );
        return;
      }
      if (key === '1' || key === '2' || key === '3' || key === '4') {
        const presetMap: Record<string, StageState['cameraPreset']> = {
          '1': 'hero',
          '2': 'closeup',
          '3': 'low_angle',
          '4': 'orbit_wide',
        };
        timelineCameraOverrideRef.current = false;
        callbacksRef.current.onUpdateStage(
          { cameraPreset: presetMap[key] },
          { recordHistory: false }
        );
        return;
      }

      if (key === 'g') {
        e.preventDefault();
        setShowSafeZones((prev) => {
          const next = !prev;
          setShowThirdsGrid(next);
          return next;
        });
        return;
      }

      if (key === 'h') {
        setDockOpen((prev) => !prev);
      } else if (key === 'w') {
        callbacksRef.current.onUpdateStage({ gizmoMode: 'translate' }, { recordHistory: false });
      } else if (key === 'e') {
        callbacksRef.current.onUpdateStage({ gizmoMode: 'rotate' }, { recordHistory: false });
      } else if (key === 'r') {
        callbacksRef.current.onUpdateStage({ gizmoMode: 'scale' }, { recordHistory: false });
      } else if (key === 'q') {
        callbacksRef.current.onUpdateStage({ gizmoMode: 'select' }, { recordHistory: false });
      } else if (key === 'x') {
        callbacksRef.current.onUpdateStage(
          { snapEnabled: !stageStateRef.current.snapEnabled },
          { recordHistory: false }
        );
      } else if (key === 'f') {
        timelineCameraOverrideRef.current = false;
        focusSelectedRef.current?.();
      } else if (key === 'delete' || key === 'backspace') {
        const selId = stageStateRef.current.selectedObjectId;
        if (selId) {
          e.preventDefault();
          callbacksRef.current.onDeleteSceneObject(selId);
        }
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [handleScrubTimeline, handleToggleTimelineExpanded, handleToggleTimelinePlay]);

  // Mount Three.js renderer, scene, OrbitControls, TransformControls, Raycaster & multi-object graph once
  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    const isSoftwareGl = (() => {
      const probeCanvas = document.createElement('canvas');
      const gl = probeCanvas.getContext('webgl2');
      if (!gl) return true;
      const ext = gl.getExtension('WEBGL_debug_renderer_info');
      const param = ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER;
      const gpu = String(gl.getParameter(param));
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      return /SwiftShader|llvmpipe|softpipe|Software|Basic Render/i.test(gpu);
    })();
    setIsSoftwareGlRuntime(isSoftwareGl);

    const width = container.clientWidth || window.innerWidth;
    const height = container.clientHeight || window.innerHeight;

    const renderer = new THREE.WebGLRenderer({
      antialias: !isSoftwareGl,
      powerPreference: 'high-performance',
    });
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.1;
    renderer.setPixelRatio(isSoftwareGl ? 1 : Math.min(window.devicePixelRatio, 2));
    renderer.setSize(width, height);
    renderer.shadowMap.enabled = !isSoftwareGl;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const onContextLost = (e: Event) => {
      e.preventDefault();
      setWebglLost(true);
    };
    const onContextRestored = () => setWebglLost(false);
    renderer.domElement.addEventListener('webglcontextlost', onContextLost);
    renderer.domElement.addEventListener('webglcontextrestored', onContextRestored);

    const scene = new THREE.Scene();
    const initialEffective = resolveEffectiveLightingRig(
      stageStateRef.current.lightingPreset,
      stageStateRef.current.lightingSettings
    );
    scene.background = new THREE.Color(initialEffective.bgHex);
    scene.fog = new THREE.FogExp2(initialEffective.bgHex, initialEffective.fogDensity);

    // Mandatory studio environment map on every device
    const pmremGenerator = new THREE.PMREMGenerator(renderer);
    const roomEnv = new RoomEnvironment();
    const envTarget = pmremGenerator.fromScene(roomEnv, 0.04);
    scene.environment = envTarget.texture;
    roomEnv.dispose();
    pmremGenerator.dispose();

    const camera = new THREE.PerspectiveCamera(
      stageStateRef.current.fov,
      width / height,
      0.1,
      140
    );
    const initCam = CAMERA_PRESETS[stageStateRef.current.cameraPreset];
    camera.position.set(...initCam.pos);

    const orbitControls = new OrbitControls(camera, renderer.domElement);
    orbitControls.target.set(...initCam.target);
    orbitControls.enableDamping = !isSoftwareGl;
    orbitControls.dampingFactor = 0.07;
    orbitControls.minDistance = 1.4;
    orbitControls.maxDistance = 26;
    orbitControls.maxPolarAngle = Math.PI * 0.488;
    orbitControls.addEventListener('start', () => {
      cameraGoalRef.current.active = false;
      timelineCameraOverrideRef.current = false;
    });
    orbitControls.update();

    getViewportCameraRef.current = () => ({
      pos: [
        Number(camera.position.x.toFixed(3)),
        Number(camera.position.y.toFixed(3)),
        Number(camera.position.z.toFixed(3)),
      ],
      target: [
        Number(orbitControls.target.x.toFixed(3)),
        Number(orbitControls.target.y.toFixed(3)),
        Number(orbitControls.target.z.toFixed(3)),
      ],
      fov: Number(camera.fov.toFixed(1)),
    });

    // Interactive TransformControls (Three.js r187 API: attach helper via getHelper())
    const transformControls = new TransformControls(camera, renderer.domElement);
    transformControls.setSize(0.85);
    const transformHelper = transformControls.getHelper();
    scene.add(transformHelper);

    transformControls.addEventListener('dragging-changed', (event) => {
      const dragging = Boolean((event as { value?: boolean }).value);
      isGizmoDraggingRef.current = dragging;
      orbitControls.enabled = !dragging;

      if (!dragging && transformControls.object) {
        const objId = transformControls.object.userData.sceneObjectId as string | undefined;
        if (objId) {
          const obj3d = transformControls.object;
          callbacksRef.current.onUpdateSceneObject(
            objId,
            {
              position: [
                Number(obj3d.position.x.toFixed(3)),
                Number(obj3d.position.y.toFixed(3)),
                Number(obj3d.position.z.toFixed(3)),
              ],
              rotation: [
                Number(obj3d.rotation.x.toFixed(3)),
                Number(obj3d.rotation.y.toFixed(3)),
                Number(obj3d.rotation.z.toFixed(3)),
              ],
              scale: [
                Number(Math.max(0.05, obj3d.scale.x).toFixed(3)),
                Number(Math.max(0.05, obj3d.scale.y).toFixed(3)),
                Number(Math.max(0.05, obj3d.scale.z).toFixed(3)),
              ],
            },
            { recordHistory: true }
          );
        }
      }
    });

    // Three-point warm/cool studio lighting rig (1 shadow caster with tight frustum)
    const keyLight = new THREE.DirectionalLight(
      initialEffective.keyColorHex,
      initialEffective.keyIntensity
    );
    keyLight.position.set(...initialEffective.keyPosition);
    keyLight.castShadow = !isSoftwareGl;
    keyLight.shadow.mapSize.width = 1024;
    keyLight.shadow.mapSize.height = 1024;
    keyLight.shadow.camera.near = 0.5;
    keyLight.shadow.camera.far = 32;
    keyLight.shadow.camera.left = -9;
    keyLight.shadow.camera.right = 9;
    keyLight.shadow.camera.top = 9;
    keyLight.shadow.camera.bottom = -9;
    keyLight.shadow.bias = -0.0005;
    keyLight.shadow.normalBias = 0.02;
    keyLight.shadow.radius = initialEffective.shadowSoftness;
    scene.add(keyLight);

    const hemiLight = new THREE.HemisphereLight(
      initialEffective.hemiSkyHex,
      initialEffective.hemiGroundHex,
      initialEffective.fillIntensity
    );
    scene.add(hemiLight);

    const rimLight = new THREE.DirectionalLight(
      initialEffective.rimColorHex,
      initialEffective.rimIntensity
    );
    rimLight.position.set(-4.5, 4.2, -5.5);
    scene.add(rimLight);

    // Volumetric God-Rays aligned to the live sun vector
    const volumetricGodRays = buildVolumetricGodRays();
    scene.add(volumetricGodRays.group);

    // Selective Cinema Bloom post-processing (auto-disabled on software WebGL for smooth framerate)
    let composer: EffectComposer | null = null;
    let bloomPass: UnrealBloomPass | null = null;
    let composerRenderTarget: THREE.WebGLRenderTarget | null = null;
    if (!isSoftwareGl) {
      composerRenderTarget = new THREE.WebGLRenderTarget(width, height, {
        type: THREE.HalfFloatType,
        samples: 4,
      });
      composer = new EffectComposer(renderer, composerRenderTarget);
      composer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      composer.setSize(width, height);
      composer.addPass(new RenderPass(scene, camera));
      bloomPass = new UnrealBloomPass(
        new THREE.Vector2(width, height),
        initialEffective.bloomStrength,
        0.42,
        initialEffective.bloomThreshold
      );
      composer.addPass(bloomPass);
      composer.addPass(new OutputPass());
    }

    const renderPipeline = (bloomOn: boolean, bloomStrength: number, bloomThreshold: number) => {
      if (!isSoftwareGl && composer && bloomPass && bloomOn) {
        bloomPass.strength = bloomStrength;
        bloomPass.threshold = bloomThreshold;
        composer.render();
      } else {
        renderer.render(scene, camera);
      }
    };

    const maxAnisotropy = renderer.capabilities.getMaxAnisotropy();

    // Shared soft radial contact shadow texture for grounded actors & props
    const contactShadowTex = createContactShadowTexture();
    const sharedContactGeo = new THREE.CircleGeometry(0.95, 24);
    const sharedContactMat = new THREE.MeshBasicMaterial({
      map: contactShadowTex,
      transparent: true,
      opacity: 0.46,
      depthWrite: false,
    });

    // Crisp amber ground selection ring highlighting active object
    const selectionRingGeo = new THREE.RingGeometry(0.76, 0.86, 36);
    const selectionRingMat = new THREE.MeshBasicMaterial({
      color: '#F59E0B',
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.85,
      depthWrite: false,
      polygonOffset: true,
      polygonOffsetFactor: -2,
    });
    const selectionRing = new THREE.Mesh(selectionRingGeo, selectionRingMat);
    selectionRing.rotation.x = -Math.PI / 2;
    selectionRing.position.y = 0.03;
    selectionRing.visible = false;
    scene.add(selectionRing);

    // Subtle snap grid helper visible when Snap-to-Grid (X) is active
    const gridHelper = new THREE.GridHelper(16, 64, '#F59E0B', '#253042');
    gridHelper.position.y = 0.024;
    (gridHelper.material as THREE.Material).transparent = true;
    (gridHelper.material as THREE.Material).opacity = 0.28;
    gridHelper.visible = false;
    scene.add(gridHelper);

    // Multi-Object Scene Graph Manager
    const actorsRoot = new THREE.Group();
    actorsRoot.name = 'SceneObjectsRoot';
    scene.add(actorsRoot);

    const managedNodes = new Map<string, ManagedSceneNode>();
    let activeDioramaId: EnvironmentDioramaId | '' = '';
    let activeDiorama: BuiltDiorama | null = null;
    let disposed = false;

    const createManagedNode = (obj: SceneObject): ManagedSceneNode => {
      const wrapper = new THREE.Group();
      wrapper.name = `SceneNode_${obj.id}`;
      wrapper.position.set(...obj.position);
      wrapper.rotation.set(...obj.rotation);
      wrapper.scale.set(...obj.scale);
      wrapper.visible = obj.visible;
      wrapper.userData.sceneObjectId = obj.id;

      // Ground contact shadow disc inside wrapper (does not interfere with raycast)
      const shadowDisc = new THREE.Mesh(sharedContactGeo, sharedContactMat);
      shadowDisc.rotation.x = -Math.PI / 2;
      shadowDisc.position.y = 0.016;
      shadowDisc.raycast = () => {};
      wrapper.add(shadowDisc);

      if (obj.kind === 'character') {
        const charSpec =
          charactersRef.current.find((c) => c.id === obj.assetId) ??
          charactersRef.current[0];
        const expr = obj.expression ?? charSpec.defaultExpression ?? 'neutral';
        const rig = buildRobloxCharacterRig(charSpec, expr, maxAnisotropy);
        wrapper.add(rig.root);
        tagSubtreeWithObjectId(wrapper, obj.id);

        return {
          id: obj.id,
          kind: 'character',
          assetId: obj.assetId,
          specSignature: getCharacterSpecSignature(charSpec),
          group: wrapper,
          rig,
          lastFaceKey: '',
          disposeContent: () => rig.dispose(),
        };
      }

      if (obj.kind === 'prop') {
        const propId = (obj.assetId as ModularPropId) || 'wooden_crate';
        const built = buildModularProp(propId);
        wrapper.add(built.root);
        tagSubtreeWithObjectId(wrapper, obj.id);
        return {
          id: obj.id,
          kind: 'prop',
          assetId: obj.assetId,
          group: wrapper,
          disposeContent: () => built.dispose(),
        };
      }

      if (obj.kind === 'procedural' && obj.proceduralBlueprint) {
        const built = buildProceduralAssetGroup(obj.proceduralBlueprint);
        wrapper.add(built.group);
        tagSubtreeWithObjectId(wrapper, obj.id);
        return {
          id: obj.id,
          kind: 'procedural',
          assetId: obj.assetId,
          group: wrapper,
          disposeContent: () => built.dispose(),
        };
      }

      // Custom / Cloud Blender / Internet URL GLB node
      const node: ManagedSceneNode = {
        id: obj.id,
        kind: 'glb',
        assetId: obj.assetId,
        group: wrapper,
        disposeContent: () => {},
        glbLoaded: false,
        glbLoading: false,
      };

      const mountBuffer = (buf: ArrayBuffer, cleanupProxy?: () => void) => {
        node.glbLoading = true;
        buildGlbSceneObject(buf, obj.name)
          .then((built) => {
            if (disposed || !managedNodes.has(obj.id)) {
              built.dispose();
              return;
            }
            if (cleanupProxy) cleanupProxy();
            wrapper.add(built.root);
            tagSubtreeWithObjectId(wrapper, obj.id);
            node.disposeContent = built.dispose;
            node.glbLoaded = true;
            node.glbLoading = false;
          })
          .catch(() => {
            node.glbLoading = false;
            callbacksRef.current.onNotify(`Could not parse .glb geometry for "${obj.name}".`);
          });
      };

      const existingBuffer = getGlbBuffer(obj.assetId);
      if (existingBuffer) {
        mountBuffer(existingBuffer);
      } else if (obj.remoteRepoPath || obj.remoteAssetUrl) {
        // Show subtle amber wireframe loading proxy while fetching from server proxy
        const proxyGeo = new THREE.BoxGeometry(1.1, 1.5, 1.1);
        const proxyMat = new THREE.MeshStandardMaterial({
          color: '#F59E0B',
          wireframe: true,
          roughness: 0.4,
        });
        const proxyMesh = new THREE.Mesh(proxyGeo, proxyMat);
        proxyMesh.position.y = 0.75;
        wrapper.add(proxyMesh);
        tagSubtreeWithObjectId(wrapper, obj.id);

        let proxyDisposed = false;
        const disposeProxy = () => {
          if (proxyDisposed) return;
          proxyDisposed = true;
          wrapper.remove(proxyMesh);
          proxyGeo.dispose();
          proxyMat.dispose();
        };
        node.disposeContent = disposeProxy;
        node.glbLoading = true;

        const bufferPromise = obj.remoteRepoPath
          ? fetchBlenderModelBuffer(obj.remoteRepoPath)
          : fetch(`/api/assets/fetch-url?url=${encodeURIComponent(obj.remoteAssetUrl!)}`).then(
              async (resp) => {
                if (!resp.ok) {
                  const errBody = (await resp.json().catch(() => ({}))) as { error?: string };
                  throw new Error(errBody.error || `HTTP ${resp.status}`);
                }
                return resp.arrayBuffer();
              }
            );

        bufferPromise
          .then((buf) => {
            if (disposed || !managedNodes.has(obj.id)) return;
            storeGlbBuffer(obj.assetId, buf);
            mountBuffer(buf, disposeProxy);
          })
          .catch((err) => {
            node.glbLoading = false;
            callbacksRef.current.onNotify(
              err instanceof Error
                ? `Could not load "${obj.name}": ${err.message}`
                : `Could not load external 3D asset "${obj.name}".`
            );
          });
      } else {
        // Placeholder bounding proxy if project JSON referenced a local .glb not yet re-dropped
        const proxyGeo = new THREE.BoxGeometry(1.1, 1.6, 1.1);
        const proxyMat = new THREE.MeshStandardMaterial({
          color: '#38BDF8',
          wireframe: true,
          roughness: 0.4,
        });
        const proxyMesh = new THREE.Mesh(proxyGeo, proxyMat);
        proxyMesh.position.y = 0.8;
        wrapper.add(proxyMesh);
        tagSubtreeWithObjectId(wrapper, obj.id);
        node.disposeContent = () => {
          proxyGeo.dispose();
          proxyMat.dispose();
        };
      }

      return node;
    };

    const syncSceneGraph = () => {
      const st = stageStateRef.current;

      // 1. Sync environment diorama
      if (st.dioramaId !== activeDioramaId) {
        if (activeDiorama) {
          scene.remove(activeDiorama.group);
          activeDiorama.dispose();
        }
        activeDiorama = buildEnvironmentDiorama(st.dioramaId, maxAnisotropy);
        scene.add(activeDiorama.group);
        activeDioramaId = st.dioramaId;
      }

      // 2. Remove deleted nodes
      const activeIds = new Set(st.sceneObjects.map((o) => o.id));
      for (const [id, node] of managedNodes.entries()) {
        if (!activeIds.has(id)) {
          if (transformControls.object === node.group) {
            transformControls.detach();
          }
          actorsRoot.remove(node.group);
          node.disposeContent();
          managedNodes.delete(id);
        }
      }

      // 3. Create or update active nodes (rebuilding characters live when Asset Vault appearance changes)
      for (const obj of st.sceneObjects) {
        let node = managedNodes.get(obj.id);
        const charSpecForSig =
          obj.kind === 'character'
            ? charactersRef.current.find((c) => c.id === obj.assetId) ?? charactersRef.current[0]
            : undefined;
        const desiredSig = charSpecForSig ? getCharacterSpecSignature(charSpecForSig) : undefined;

        if (
          !node ||
          node.kind !== obj.kind ||
          node.assetId !== obj.assetId ||
          (obj.kind === 'character' && node.specSignature !== desiredSig)
        ) {
          if (node) {
            if (transformControls.object === node.group) {
              transformControls.detach();
            }
            actorsRoot.remove(node.group);
            node.disposeContent();
          }
          node = createManagedNode(obj);
          actorsRoot.add(node.group);
          managedNodes.set(obj.id, node);
        }

        node.group.visible = obj.visible;

        // Avoid overwriting live transform while user is actively dragging TransformControls
        const beingDragged =
          isGizmoDraggingRef.current && transformControls.object === node.group;
        if (!beingDragged) {
          node.group.position.set(...obj.position);
          node.group.rotation.set(...obj.rotation);
          node.group.scale.set(...obj.scale);
        }
      }

      // 4. Sync TransformControls attachment, mode & snap
      const selectedObj =
        st.sceneObjects.find((o) => o.id === st.selectedObjectId) ?? null;
      const selectedNode = selectedObj ? managedNodes.get(selectedObj.id) : undefined;

      if (
        selectedObj &&
        selectedNode &&
        selectedObj.visible &&
        !selectedObj.locked &&
        st.gizmoMode !== 'select'
      ) {
        if (transformControls.object !== selectedNode.group) {
          transformControls.attach(selectedNode.group);
        }
        transformControls.setMode(st.gizmoMode);
      } else if (transformControls.object) {
        transformControls.detach();
      }

      transformControls.setTranslationSnap(st.snapEnabled ? 0.25 : null);
      transformControls.setRotationSnap(
        st.snapEnabled ? THREE.MathUtils.degToRad(15) : null
      );
      transformControls.setScaleSnap(st.snapEnabled ? 0.1 : null);
      gridHelper.visible = st.snapEnabled;

      // Update amber selection ring beneath selected object
      if (selectedNode && selectedObj?.visible) {
        selectionRing.visible = true;
        selectionRing.position.x = selectedNode.group.position.x;
        selectionRing.position.z = selectedNode.group.position.z;
        const ringScale = Math.max(
          0.85,
          Math.max(selectedNode.group.scale.x, selectedNode.group.scale.z)
        );
        selectionRing.scale.setScalar(ringScale);
      } else {
        selectionRing.visible = false;
      }
    };

    syncSceneGraph();

    // Focus camera cleanly onto currently selected object (F shortcut)
    focusSelectedRef.current = () => {
      const selId = stageStateRef.current.selectedObjectId;
      if (!selId) return;
      const node = managedNodes.get(selId);
      if (!node) return;
      _focusBox.setFromObject(node.group);
      if (_focusBox.isEmpty()) {
        _focusCenter.copy(node.group.position).add(new THREE.Vector3(0, 1.3, 0));
        _focusSize.set(2, 2.5, 2);
      } else {
        _focusBox.getCenter(_focusCenter);
        _focusBox.getSize(_focusSize);
      }
      const radius = Math.max(1.2, Math.max(_focusSize.x, _focusSize.y, _focusSize.z));
      cameraGoalRef.current.target.copy(_focusCenter);
      cameraGoalRef.current.pos.set(
        _focusCenter.x + radius * 1.15,
        _focusCenter.y + radius * 0.65,
        _focusCenter.z + radius * 1.9
      );
      cameraGoalRef.current.active = true;
    };

    // Raycaster Click-to-Select directly in the 3D viewport
    let pointerDownPos: { x: number; y: number } | null = null;
    const onPointerDown = (e: PointerEvent) => {
      if (e.button !== 0) return;
      pointerDownPos = { x: e.clientX, y: e.clientY };
    };
    const onPointerUp = (e: PointerEvent) => {
      if (e.button !== 0 || !pointerDownPos || isGizmoDraggingRef.current) {
        pointerDownPos = null;
        return;
      }
      const dx = e.clientX - pointerDownPos.x;
      const dy = e.clientY - pointerDownPos.y;
      pointerDownPos = null;
      if (Math.hypot(dx, dy) > 5) return; // User orbited/dragged

      const rect = renderer.domElement.getBoundingClientRect();
      _pointerNdc.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      _pointerNdc.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;

      _raycaster.setFromCamera(_pointerNdc, camera);
      const targets = Array.from(managedNodes.values())
        .filter((n) => n.group.visible)
        .map((n) => n.group);
      const hits = _raycaster.intersectObjects(targets, true);

      if (hits.length > 0) {
        const hitId = findSceneObjectId(hits[0].object);
        if (hitId) {
          callbacksRef.current.onUpdateStage(
            { selectedObjectId: hitId },
            { recordHistory: false }
          );
        }
      }
    };
    renderer.domElement.addEventListener('pointerdown', onPointerDown);
    renderer.domElement.addEventListener('pointerup', onPointerUp);

    // Procedural VFX Particle System via InstancedMesh (110 pooled particles)
    const PARTICLE_COUNT = 110;
    const particleGeo = new THREE.DodecahedronGeometry(0.11, 0);
    const particleMat = new THREE.MeshStandardMaterial({
      color: 0xffffff,
      roughness: 0.35,
      metalness: 0.1,
      emissive: '#FF6B1A',
      emissiveIntensity: 1.5,
      transparent: true,
      opacity: 0.88,
    });
    const particleMesh = new THREE.InstancedMesh(particleGeo, particleMat, PARTICLE_COUNT);
    particleMesh.frustumCulled = false;
    scene.add(particleMesh);

    const particles: ParticleDatum[] = Array.from({ length: PARTICLE_COUNT }, (_, i) => ({
      x: 0,
      y: -10,
      z: 0,
      vx: 0,
      vy: 0,
      vz: 0,
      age: (i / PARTICLE_COUNT) * 1.6,
      life: 1.2 + (i % 7) * 0.15,
      scale: 0.5,
      rotSpeed: (i % 2 === 0 ? 1 : -1) * 2.5,
    }));

    const respawnParticle = (p: ParticleDatum, vfx: VfxTypeId, idx: number) => {
      const seed = (idx * 73.13 + Math.random() * 100) % 1;
      const angle = seed * Math.PI * 2;
      const radius = 0.5 + Math.random() * 3.0;
      p.age = 0;

      if (vfx === 'fire_embers' || vfx === 'charring_burn') {
        p.x = Math.cos(angle) * radius * 0.9;
        p.y = 0.1 + Math.random() * 0.4;
        p.z = Math.sin(angle) * radius * 0.9;
        p.vx = (Math.random() - 0.5) * 0.8;
        p.vy = vfx === 'fire_embers' ? 2.2 + Math.random() * 2.4 : 0.9 + Math.random() * 1.1;
        p.vz = (Math.random() - 0.5) * 0.8;
        p.life = 1.1 + Math.random() * 0.9;
        p.scale = 0.45 + Math.random() * 0.65;
      } else if (vfx === 'water_splash' || vfx === 'bobbing_water') {
        p.x = Math.cos(angle) * (0.4 + Math.random() * 1.5);
        p.y = 0.12;
        p.z = Math.sin(angle) * (0.4 + Math.random() * 1.5);
        p.vx = Math.cos(angle) * (1.2 + Math.random() * 2.2);
        p.vy = vfx === 'water_splash' ? 2.8 + Math.random() * 2.5 : 0.6 + Math.random() * 0.7;
        p.vz = Math.sin(angle) * (1.2 + Math.random() * 2.2);
        p.life = 0.85 + Math.random() * 0.6;
        p.scale = 0.4 + Math.random() * 0.45;
      } else if (vfx === 'rock_shatter') {
        p.x = Math.cos(angle) * 0.8;
        p.y = 0.18;
        p.z = Math.sin(angle) * 0.8;
        p.vx = Math.cos(angle) * (2.5 + Math.random() * 3.0);
        p.vy = 3.6 + Math.random() * 3.2;
        p.vz = Math.sin(angle) * (2.5 + Math.random() * 3.0);
        p.life = 1.0 + Math.random() * 0.5;
        p.scale = 0.75 + Math.random() * 1.1;
      } else if (vfx === 'gas_smoke') {
        p.x = Math.cos(angle) * radius * 0.95;
        p.y = 0.2;
        p.z = Math.sin(angle) * radius * 0.95;
        p.vx = (Math.random() - 0.5) * 0.45;
        p.vy = 0.75 + Math.random() * 0.8;
        p.vz = (Math.random() - 0.5) * 0.45;
        p.life = 2.0 + Math.random() * 1.2;
        p.scale = 1.3 + Math.random() * 1.5;
      } else if (vfx === 'rain_storm') {
        p.x = (Math.random() - 0.5) * 11;
        p.y = 5.5 + Math.random() * 3.5;
        p.z = (Math.random() - 0.5) * 11;
        p.vx = -1.4;
        p.vy = -12.5;
        p.vz = -0.6;
        p.life = 0.65 + Math.random() * 0.35;
        p.scale = 0.28;
      }
    };

    let lastVfxMode: VfxTypeId = 'none';

    if (!isSoftwareGl) {
      renderer.compile(scene, camera);
    }

    // Export high-res PNG snapshot cleanly inside same draw tick (temporarily hiding gizmo/ring)
    exportShotRef.current = () => {
      const prevRingVis = selectionRing.visible;
      const prevHelperVis = transformHelper.visible;
      selectionRing.visible = false;
      transformHelper.visible = false;
      const snapLight = resolveEffectiveLightingRig(
        stageStateRef.current.lightingPreset,
        stageStateRef.current.lightingSettings
      );
      renderPipeline(
        snapLight.bloomEnabled,
        snapLight.bloomStrength,
        snapLight.bloomThreshold
      );
      const dataUrl = renderer.domElement.toDataURL('image/png');
      selectionRing.visible = prevRingVis;
      transformHelper.visible = prevHelperVis;
      const link = document.createElement('a');
      link.download = `bloxforge-scene-${stageStateRef.current.lightingPreset}.png`;
      link.href = dataUrl;
      link.click();
    };

    const handleResize = () => {
      if (!mountRef.current) return;
      const w = mountRef.current.clientWidth || window.innerWidth;
      const h = mountRef.current.clientHeight || window.innerHeight;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
      if (composer) {
        composer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        composer.setSize(w, h);
      }
      if (bloomPass) {
        bloomPass.resolution.set(w, h);
      }
    };
    window.addEventListener('resize', handleResize);
    const resizeObserver = new ResizeObserver(handleResize);
    resizeObserver.observe(container);

    // Software-WebGL-safe frame pacing using afterDraw(tick)
    let frameId = 0;
    let simTime = 0;
    let prevNow = performance.now();
    let lastTimelineUiSyncMs = 0;

    // Saved viewport state for deterministic / real-time offscreen video export sessions
    let exportSavedState: {
      width: number;
      height: number;
      pixelRatio: number;
      aspect: number;
      fov: number;
      camPos: THREE.Vector3;
      camTarget: THREE.Vector3;
      ringVisible: boolean;
      helperVisible: boolean;
      gridVisible: boolean;
    } | null = null;

    function afterDraw(cb: () => void) {
      const gl = renderer.getContext() as WebGL2RenderingContext;
      const sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
      gl.flush();
      const poll = () => {
        if (disposed) {
          if (sync) gl.deleteSync(sync);
          return;
        }
        const state = sync && gl.getSyncParameter(sync, gl.SYNC_STATUS);
        if (state === gl.UNSIGNALED) {
          frameId = window.setTimeout(poll, 5);
        } else {
          if (sync) gl.deleteSync(sync);
          frameId = window.setTimeout(cb, 80);
        }
      };
      frameId = window.setTimeout(poll, 5);
    }

    const renderSceneStep = (
      dt: number,
      exportOverride?: { timeSec: number; dtSec: number }
    ) => {
      const st = stageStateRef.current;
      const tl = timelineRef.current;
      const isExportFrame = Boolean(exportOverride);
      const isTimelineActive = isExportFrame || tl.timelineMode;

      const evalTime = exportOverride
        ? exportOverride.timeSec
        : isTimelineActive
        ? liveTimeSecRef.current
        : simTime;

      if (!exportOverride) {
        if (isTimelineActive) {
          if (timelinePlayingRef.current) {
            let nextT = liveTimeSecRef.current + dt;
            if (nextT >= tl.durationSec) {
              nextT = 0;
              audioRuntimeRef.current?.startPlayback(
                0,
                tl.durationSec,
                tl.audioTracks,
                tl.deadSilenceZones,
                st.vfx === 'rain_storm' ||
                  st.vfx === 'gas_smoke' ||
                  tl.vfxClips.some((v) => v.vfxType === 'rain_storm' || v.vfxType === 'gas_smoke')
              );
            }
            liveTimeSecRef.current = nextT;
            const nowMs = performance.now();
            if (nowMs - lastTimelineUiSyncMs >= 75) {
              lastTimelineUiSyncMs = nowMs;
              callbacksRef.current.onUpdateTimeline({
                ...tl,
                currentTimeSec: Number(nextT.toFixed(3)),
              });
            }
          }
          simTime = liveTimeSecRef.current;
        } else if (st.playing) {
          simTime += dt;
        }
      } else {
        simTime = exportOverride.timeSec;
      }

      syncSceneGraph();

      if (isExportFrame) {
        selectionRing.visible = false;
        transformHelper.visible = false;
        gridHelper.visible = false;
      }

      // Lighting Evaluation (Timeline Shift Track vs Live Manual Inspector / Preset)
      const effectiveLighting = resolveEffectiveLightingRig(st.lightingPreset, st.lightingSettings);
      const evalLighting = isTimelineActive
        ? evaluateLightingAtTime(tl.lightingKeyframes, evalTime)
        : null;

      keyLight.shadow.radius = effectiveLighting.shadowSoftness;

      if (evalLighting) {
        keyLight.color.setRGB(
          evalLighting.keyColorRgb[0],
          evalLighting.keyColorRgb[1],
          evalLighting.keyColorRgb[2]
        );
        keyLight.intensity = evalLighting.keyIntensity;
        keyLight.position.set(...evalLighting.keyPosition);
        hemiLight.color.set(evalLighting.hemiSkyHex);
        hemiLight.groundColor.set(evalLighting.hemiGroundHex);
        hemiLight.intensity = evalLighting.hemiIntensity;
        rimLight.color.set(evalLighting.rimColorHex);
        rimLight.intensity = evalLighting.rimIntensity;
        if (scene.background instanceof THREE.Color) {
          scene.background.set(evalLighting.bgHex);
        }
        if (scene.fog instanceof THREE.FogExp2) {
          scene.fog.color.set(evalLighting.bgHex);
          scene.fog.density = evalLighting.fogDensity;
        }
        renderer.toneMappingExposure = evalLighting.exposure;
      } else {
        const dampLight = 1 - Math.exp(-8.5 * dt);

        _scratchColorA.setRGB(
          effectiveLighting.keyColorRgb.r,
          effectiveLighting.keyColorRgb.g,
          effectiveLighting.keyColorRgb.b
        );
        keyLight.color.lerp(_scratchColorA, dampLight);
        keyLight.intensity = THREE.MathUtils.lerp(
          keyLight.intensity,
          effectiveLighting.keyIntensity,
          dampLight
        );
        _scratchPos.set(...effectiveLighting.keyPosition);
        keyLight.position.lerp(_scratchPos, dampLight);

        _scratchColorA.set(effectiveLighting.hemiSkyHex);
        hemiLight.color.lerp(_scratchColorA, dampLight);
        _scratchColorB.set(effectiveLighting.hemiGroundHex);
        hemiLight.groundColor.lerp(_scratchColorB, dampLight);
        hemiLight.intensity = THREE.MathUtils.lerp(
          hemiLight.intensity,
          effectiveLighting.fillIntensity,
          dampLight
        );

        _scratchColorA.set(effectiveLighting.rimColorHex);
        rimLight.color.lerp(_scratchColorA, dampLight);
        rimLight.intensity = THREE.MathUtils.lerp(
          rimLight.intensity,
          effectiveLighting.rimIntensity,
          dampLight
        );

        _scratchColorA.set(effectiveLighting.bgHex);
        if (scene.background instanceof THREE.Color) {
          scene.background.lerp(_scratchColorA, dampLight);
        }
        if (scene.fog instanceof THREE.FogExp2) {
          scene.fog.color.lerp(_scratchColorA, dampLight);
          scene.fog.density = THREE.MathUtils.lerp(
            scene.fog.density,
            effectiveLighting.fogDensity,
            dampLight
          );
        }
        renderer.toneMappingExposure = THREE.MathUtils.lerp(
          renderer.toneMappingExposure,
          effectiveLighting.exposure,
          dampLight
        );
      }

      // Sync Volumetric God-Ray light shafts to live sun angle & color
      volumetricGodRays.update(
        keyLight.position,
        keyLight.color,
        keyLight.intensity,
        effectiveLighting.godRaysEnabled
      );

      // Camera Evaluation (Timeline Shot Sequencer vs Static Orbit/Preset)
      const evalCam =
        isExportFrame
          ? evaluateCameraAtTime(tl.shots, evalTime)
          : isTimelineActive && (timelinePlayingRef.current || timelineCameraOverrideRef.current)
            ? evaluateCameraAtTime(tl.shots, evalTime)
            : null;

      if (evalCam) {
        camera.position.set(...evalCam.pos);
        orbitControls.target.set(...evalCam.target);
        if (Math.abs(camera.fov - evalCam.fov) > 0.02) {
          camera.fov = evalCam.fov;
          camera.updateProjectionMatrix();
        }
      } else if (!isExportFrame) {
        // Smooth FOV damping
        if (Math.abs(camera.fov - st.fov) > 0.05) {
          camera.fov = THREE.MathUtils.lerp(camera.fov, st.fov, 1 - Math.exp(-7 * dt));
          camera.updateProjectionMatrix();
        }

        // Smooth Camera Preset / Focus transition
        if (cameraGoalRef.current.active) {
          const camAlpha = 1 - Math.exp(-6 * dt);
          camera.position.lerp(cameraGoalRef.current.pos, camAlpha);
          orbitControls.target.lerp(cameraGoalRef.current.target, camAlpha);
          if (
            camera.position.distanceTo(cameraGoalRef.current.pos) < 0.03 &&
            orbitControls.target.distanceTo(cameraGoalRef.current.target) < 0.03
          ) {
            cameraGoalRef.current.active = false;
          }
        }
      }
      if (isExportFrame) {
        camera.lookAt(orbitControls.target);
      } else {
        orbitControls.update();
      }

      // VFX track evaluation (needed both for character bobbing_water & particle system)
      const evalVfx = isTimelineActive
        ? evaluateVfxAtTime(tl.vfxClips, evalTime)
        : null;
      const activeVfx = evalVfx ? evalVfx.vfxType : st.vfx;
      const activeVfxIntensity = evalVfx ? evalVfx.intensity : 1;

      // Animate EVERY character rig independently with true R15 joints + natural blinking
      const k =
        isExportFrame || (isTimelineActive && !timelinePlayingRef.current)
          ? 1
          : 1 - Math.exp(-10 * dt);
      let actorIndex = 0;
      for (const obj of st.sceneObjects) {
        const node = managedNodes.get(obj.id);
        if (!node?.rig || !obj.visible) continue;

        const rig = node.rig;
        const charSpec =
          charactersRef.current.find((c) => c.id === obj.assetId) ?? charactersRef.current[0];
        const t = simTime + actorIndex * 0.75;
        const myActorSeed = actorIndex + 1;
        actorIndex++;

        const evalChar = isTimelineActive
          ? evaluateCharacterAtTime(tl.characterKeyframes, obj.id, evalTime, tl.fps)
          : null;

        if (evalChar && !(isGizmoDraggingRef.current && st.selectedObjectId === obj.id)) {
          node.group.position.set(...evalChar.position);
          node.group.rotation.y = evalChar.rotationY;
        }

        const pose = evalChar?.pose ?? obj.pose ?? 'idle_breath';
        const bone = evalChar?.customBoneOffsets ?? obj.customBoneOffsets ?? {};
        const bobBonus = activeVfx === 'bobbing_water' ? Math.sin(t * 4.5) * 0.14 : 0;

        // 1. Live Expressive Face + Automatic Natural Blinking (2.8s-4.2s per character)
        const expr = evalChar?.expression ?? obj.expression ?? charSpec.defaultExpression ?? 'neutral';
        const autoBlinkRaw = computeNaturalBlinkAmount(
          simTime,
          myActorSeed,
          obj.autoBlink !== false
        );
        const blinkRaw = evalChar ? Math.max(autoBlinkRaw, evalChar.blink) : autoBlinkRaw;
        const blinkQuant = Math.round(blinkRaw * 10) / 10;
        const lookXVal = Number((evalChar?.lookX ?? obj.lookX ?? 0).toFixed(2));
        const lookYVal = Number((evalChar?.lookY ?? obj.lookY ?? 0).toFixed(2));
        const voLoaded = loadedAudioTracksRef.current.voiceover;
        const voCfg = tl.audioTracks?.voiceover;
        const lipSyncEval =
          isTimelineActive && voLoaded && voCfg?.lipSyncTargetObjectId === obj.id
            ? evaluateLipSyncAtTime(voLoaded.envelope, evalTime, voCfg.offsetSec)
            : null;
        const mouthOpenVal = Number(
          (lipSyncEval ? lipSyncEval.mouthOpen : (obj.mouthOpen ?? 0)).toFixed(2)
        );
        const trembleTick = expr === 'terrified' ? Math.floor(simTime * 14) : 0;
        const faceKey = `${expr}|${blinkQuant}|${lookXVal}|${lookYVal}|${mouthOpenVal}|${trembleTick}|${charSpec.skinHex}|${charSpec.irisHex ?? ''}|${charSpec.facialHair ?? ''}|${charSpec.maskStyle ?? ''}`;

        if (faceKey !== node.lastFaceKey) {
          drawRobloxFaceCanvas(rig.faceCanvas, {
            expression: expr,
            skinHex: charSpec.skinHex,
            irisColor: charSpec.irisHex ?? '#2563EB',
            browColor: charSpec.browHex ?? '#1E1918',
            blushIntensity: charSpec.blushIntensity ?? 0.42,
            blinkAmount: blinkQuant,
            lookX: lookXVal,
            lookY: lookYVal,
            mouthOpen: mouthOpenVal,
            facialHair: charSpec.facialHair ?? 'none',
            maskStyle: charSpec.maskStyle ?? 'none',
            tremblePhase: trembleTick * 0.12,
          });
          rig.faceTexture.needsUpdate = true;
          node.lastFaceKey = faceKey;
        }

        // 2. Articulated R15 Pose Choreography (Elbows, Knees, Waist, Neck, Walk Cycle & Breathing)
        const breathWave = Math.sin(t * 2.1);
        let hipY = 1.16 + breathWave * 0.032 + bobBonus;
        let waistRotX = breathWave * 0.028;
        let waistRotY = Math.sin(t * 0.9) * 0.025;
        let neckRotX = Math.sin(t * 1.6) * 0.038;
        let neckRotY = Math.sin(t * 1.1) * 0.075;
        let neckRotZ = Math.sin(t * 0.8) * 0.02;
        let lShoulderX = breathWave * 0.075;
        let lShoulderZ = 0.07 + breathWave * 0.025;
        let lElbowBend = 0.16 + breathWave * 0.04;
        let rShoulderX = -breathWave * 0.075;
        let rShoulderZ = -0.07 - breathWave * 0.025;
        let rElbowBend = 0.22 + Math.cos(t * 2.1) * 0.05;
        let lHipX = 0;
        let lKneeBend = 0.05;
        let rHipX = 0;
        let rKneeBend = 0.05;

        // Detect timeline translation velocity so moving actors automatically stride cleanly
        let autoWalkBlend = 0;
        if (isTimelineActive && evalChar) {
          const nextEval = evaluateCharacterAtTime(
            tl.characterKeyframes,
            obj.id,
            Math.min(tl.durationSec, evalTime + 0.08),
            tl.fps
          );
          if (nextEval) {
            const dx = nextEval.position[0] - evalChar.position[0];
            const dz = nextEval.position[2] - evalChar.position[2];
            const speed = Math.hypot(dx, dz) / 0.08;
            if (speed > 0.15) {
              autoWalkBlend = Math.min(1, speed / 1.4);
            }
          }
        }

        if (pose === 'walk_cycle') {
          const stride = Math.sin(t * 5.4);
          hipY = 1.15 + Math.abs(stride) * 0.065 + bobBonus;
          waistRotX = 0.08;
          waistRotY = -stride * 0.12;
          lHipX = stride * 0.56;
          lKneeBend = Math.max(0.06, -stride * 0.58 + 0.2);
          rHipX = -stride * 0.56;
          rKneeBend = Math.max(0.06, stride * 0.58 + 0.2);
          lShoulderX = -stride * 0.48;
          lElbowBend = 0.34;
          rShoulderX = stride * 0.48;
          rElbowBend = 0.34;
          neckRotX = -0.04;
        } else if (pose === 'dramatic_turn') {
          waistRotY = -0.32 + Math.sin(t * 1.4) * 0.1;
          waistRotX = 0.06;
          neckRotY = 0.38;
          neckRotX = -0.08;
          rShoulderX = -0.58;
          rElbowBend = 0.72;
          lShoulderX = 0.16;
          lElbowBend = 0.25;
          lHipX = -0.14;
          lKneeBend = 0.18;
          rHipX = 0.12;
          rKneeBend = 0.12;
        } else if (pose === 'sprint_chase') {
          const stride = Math.sin(t * 8.5);
          hipY = 1.16 + Math.abs(stride) * 0.13 + bobBonus;
          waistRotX = 0.26;
          waistRotY = -stride * 0.18;
          lHipX = stride * 0.88;
          lKneeBend = Math.max(0.1, -stride * 0.95 + 0.35);
          rHipX = -stride * 0.88;
          rKneeBend = Math.max(0.1, stride * 0.95 + 0.35);
          lShoulderX = -stride * 0.95;
          lElbowBend = 1.15;
          rShoulderX = stride * 0.95;
          rElbowBend = 1.15;
          neckRotX = -0.14;
        } else if (pose === 'knockback_fall') {
          hipY = 1.06 + Math.sin(t * 4.2) * 0.06 + bobBonus;
          waistRotX = -0.4;
          neckRotX = -0.22;
          lShoulderX = -1.25;
          lElbowBend = 0.52;
          rShoulderX = -1.08;
          rElbowBend = 0.48;
          lShoulderZ = 0.42;
          rShoulderZ = -0.42;
          lHipX = -0.36;
          lKneeBend = 0.55;
          rHipX = 0.25;
          rKneeBend = 0.32;
        } else if (pose === 'victory_fist') {
          waistRotY = 0.18;
          waistRotX = -0.06;
          rShoulderX = -2.25 + Math.sin(t * 3.5) * 0.1;
          rShoulderZ = -0.22;
          rElbowBend = 0.55;
          lShoulderX = 0.22;
          lElbowBend = 0.42;
          neckRotX = -0.14;
        } else if (pose === 'fear_recoil') {
          waistRotX = -0.2;
          waistRotY = 0.2;
          neckRotY = -0.26;
          lShoulderX = -0.82;
          lElbowBend = 1.38;
          rShoulderX = -0.9;
          rElbowBend = 1.44;
          lShoulderZ = 0.26;
          rShoulderZ = -0.26;
          lHipX = -0.26;
          lKneeBend = 0.42;
          rHipX = 0.22;
          rKneeBend = 0.28;
        } else if (autoWalkBlend > 0.05) {
          const stride = Math.sin(t * 5.6);
          hipY += Math.abs(stride) * 0.055 * autoWalkBlend;
          lHipX += stride * 0.52 * autoWalkBlend;
          rHipX -= stride * 0.52 * autoWalkBlend;
          lKneeBend += Math.max(0, -stride * 0.48 + 0.15) * autoWalkBlend;
          rKneeBend += Math.max(0, stride * 0.48 + 0.15) * autoWalkBlend;
          lShoulderX -= stride * 0.42 * autoWalkBlend;
          rShoulderX += stride * 0.42 * autoWalkBlend;
        }

        // Apply manual R15 pose overrides + subtle RMS speaking head nods on stressed voiceover peaks
        waistRotX += bone.waistPitch ?? 0;
        waistRotY += (bone.waistYaw ?? 0) + (bone.torsoYaw ?? 0);
        neckRotX += (bone.headPitch ?? 0) + (lipSyncEval?.headNodPitch ?? 0);
        neckRotY += bone.headYaw ?? 0;
        neckRotZ += bone.headRoll ?? 0;

        lShoulderX += (bone.leftShoulderPitch ?? 0) + (bone.leftArmPitch ?? 0);
        lShoulderZ += bone.leftShoulderRoll ?? 0;
        lElbowBend = Math.max(0, Math.min(2.35, lElbowBend + (bone.leftElbowBend ?? 0)));

        rShoulderX += (bone.rightShoulderPitch ?? 0) + (bone.rightArmPitch ?? 0);
        rShoulderZ += bone.rightShoulderRoll ?? 0;
        rElbowBend = Math.max(0, Math.min(2.35, rElbowBend + (bone.rightElbowBend ?? 0)));

        lHipX += bone.leftHipPitch ?? 0;
        lKneeBend = Math.max(0, Math.min(2.25, lKneeBend + (bone.leftKneeBend ?? 0)));
        rHipX += bone.rightHipPitch ?? 0;
        rKneeBend = Math.max(0, Math.min(2.25, rKneeBend + (bone.rightKneeBend ?? 0)));

        // Auto-drop pelvis subtly when manual knees bend so kneeling/crouching stays grounded
        const manualCrouchDrop = Math.min(
          0.44,
          ((bone.leftKneeBend ?? 0) + (bone.rightKneeBend ?? 0)) * 0.14
        );
        hipY = Math.max(0.68, hipY - manualCrouchDrop);

        rig.hips.position.y = THREE.MathUtils.lerp(rig.hips.position.y, hipY, k);
        rig.waistPivot.rotation.x = THREE.MathUtils.lerp(rig.waistPivot.rotation.x, waistRotX, k);
        rig.waistPivot.rotation.y = THREE.MathUtils.lerp(rig.waistPivot.rotation.y, waistRotY, k);
        rig.neckPivot.rotation.x = THREE.MathUtils.lerp(rig.neckPivot.rotation.x, neckRotX, k);
        rig.neckPivot.rotation.y = THREE.MathUtils.lerp(rig.neckPivot.rotation.y, neckRotY, k);
        rig.neckPivot.rotation.z = THREE.MathUtils.lerp(rig.neckPivot.rotation.z, neckRotZ, k);

        rig.leftUpperArmPivot.rotation.x = THREE.MathUtils.lerp(rig.leftUpperArmPivot.rotation.x, lShoulderX, k);
        rig.leftUpperArmPivot.rotation.z = THREE.MathUtils.lerp(rig.leftUpperArmPivot.rotation.z, lShoulderZ, k);
        rig.leftForearmPivot.rotation.x = THREE.MathUtils.lerp(rig.leftForearmPivot.rotation.x, -lElbowBend, k);

        rig.rightUpperArmPivot.rotation.x = THREE.MathUtils.lerp(rig.rightUpperArmPivot.rotation.x, rShoulderX, k);
        rig.rightUpperArmPivot.rotation.z = THREE.MathUtils.lerp(rig.rightUpperArmPivot.rotation.z, rShoulderZ, k);
        rig.rightForearmPivot.rotation.x = THREE.MathUtils.lerp(rig.rightForearmPivot.rotation.x, -rElbowBend, k);

        rig.leftThighPivot.rotation.x = THREE.MathUtils.lerp(rig.leftThighPivot.rotation.x, lHipX, k);
        rig.leftShinPivot.rotation.x = THREE.MathUtils.lerp(rig.leftShinPivot.rotation.x, lKneeBend, k);
        rig.rightThighPivot.rotation.x = THREE.MathUtils.lerp(rig.rightThighPivot.rotation.x, rHipX, k);
        rig.rightShinPivot.rotation.x = THREE.MathUtils.lerp(rig.rightShinPivot.rotation.x, rKneeBend, k);

        const windAmp = 0.05 + (obj.hairWind ?? st.hairWind) * 0.22;
        for (let i = 0; i < rig.hairStrands.length; i++) {
          const strand = rig.hairStrands[i];
          strand.rotation.x = Math.sin(t * 4.2 + i * 0.65) * windAmp;
          strand.rotation.z = Math.cos(t * 3.4 + i * 0.85) * windAmp * 0.7;
        }

        const explodeAmount = obj.id === st.selectedObjectId ? st.explodedView : 0;
        for (const item of rig.partsForExplode) {
          _scratchTarget.copy(item.basePos).addScaledVector(item.explodeOffset, explodeAmount);
          item.obj.position.lerp(_scratchTarget, k);
        }
      }

      // Sync any hand-held props / forged 3D assets / GLBs attached to a character's hand socket
      const _handWorldPos = new THREE.Vector3();
      const _handWorldQuat = new THREE.Quaternion();
      const _offsetVec = new THREE.Vector3();
      const _offsetEuler = new THREE.Euler();
      const _offsetQuat = new THREE.Quaternion();
      for (const obj of st.sceneObjects) {
        if (!obj.attachedToObjectId || !obj.attachedHand) continue;
        const propNode = managedNodes.get(obj.id);
        const hostNode = managedNodes.get(obj.attachedToObjectId);
        if (!propNode || !hostNode?.rig) continue;
        hostNode.group.updateWorldMatrix(true, true);
        const socket =
          obj.attachedHand === 'left'
            ? hostNode.rig.leftHandSocket
            : hostNode.rig.rightHandSocket;
        socket.getWorldPosition(_handWorldPos);
        socket.getWorldQuaternion(_handWorldQuat);

        const bpOffset = obj.proceduralBlueprint?.handHoldOffset;
        if (bpOffset) {
          _offsetVec.set(bpOffset[0], bpOffset[1], bpOffset[2]).applyQuaternion(_handWorldQuat);
          _handWorldPos.add(_offsetVec);
        }
        const bpRot = obj.proceduralBlueprint?.handHoldRotation;
        if (bpRot) {
          _offsetEuler.set(bpRot[0], bpRot[1], bpRot[2]);
          _offsetQuat.setFromEuler(_offsetEuler);
          _handWorldQuat.multiply(_offsetQuat);
        }

        propNode.group.position.copy(_handWorldPos);
        propNode.group.quaternion.copy(_handWorldQuat);
      }

      // Diorama dynamic atmosphere (water ripple, Arctic cabin toggle & falling snow, indoor sunbeams)
      if (activeDiorama?.waterMesh) {
        activeDiorama.waterMesh.position.y =
          (st.dioramaId === 'storm_pier' ? 0.04 : 0.022) + Math.sin(simTime * 2.8) * 0.012;
      }
      if (activeDiorama?.cabinGroup) {
        activeDiorama.cabinGroup.visible = effectiveLighting.arcticCabinEnabled;
      }
      if (activeDiorama?.snowSystem) {
        const shouldSnowFall = isExportFrame
          ? true
          : isTimelineActive
            ? timelinePlayingRef.current
            : st.playing;
        if (shouldSnowFall) {
          const { positions, speeds, phases, points } = activeDiorama.snowSystem;
          const count = speeds.length;
          for (let i = 0; i < count; i++) {
            const idx = i * 3;
            positions[idx] += Math.sin(simTime * 1.15 + phases[i]) * 0.28 * dt;
            positions[idx + 1] -= speeds[i] * dt;
            if (positions[idx + 1] < 0.08) {
              positions[idx + 1] = 9.6;
            }
          }
          const posAttr = points.geometry.getAttribute('position') as THREE.BufferAttribute;
          posAttr.needsUpdate = true;
        }
      }
      if (activeDiorama?.sunbeamMaterials) {
        _scratchColorA.copy(keyLight.color).lerp(_scratchColorB.set('#FFF5DC'), 0.3);
        for (const sbMat of activeDiorama.sunbeamMaterials) {
          sbMat.color.copy(_scratchColorA);
        }
      }

      // VFX Particle System update (Timeline VFX Track or Static VFX)
      const vfx = activeVfx;
      if (evalVfx) {
        particleMesh.position.set(...evalVfx.origin);
      } else {
        particleMesh.position.set(0, 0, 0);
      }
      if (vfx !== lastVfxMode) {
        lastVfxMode = vfx;
        if (vfx === 'fire_embers') {
          particleMat.color.set('#FDE047');
          particleMat.emissive.set('#FF5500');
          particleMat.emissiveIntensity = 2.4;
          particleMat.opacity = 0.92;
        } else if (vfx === 'water_splash' || vfx === 'bobbing_water') {
          particleMat.color.set('#BAE6FD');
          particleMat.emissive.set('#0EA5E9');
          particleMat.emissiveIntensity = 0.45;
          particleMat.opacity = 0.75;
        } else if (vfx === 'rock_shatter') {
          particleMat.color.set('#64748B');
          particleMat.emissive.set('#1E293B');
          particleMat.emissiveIntensity = 0.1;
          particleMat.opacity = 1.0;
        } else if (vfx === 'gas_smoke') {
          particleMat.color.set('#94A3B8');
          particleMat.emissive.set('#334155');
          particleMat.emissiveIntensity = 0.08;
          particleMat.opacity = 0.36;
        } else if (vfx === 'charring_burn') {
          particleMat.color.set('#EA580C');
          particleMat.emissive.set('#DC2626');
          particleMat.emissiveIntensity = 2.0;
          particleMat.opacity = 0.85;
        } else if (vfx === 'rain_storm') {
          particleMat.color.set('#E0F2FE');
          particleMat.emissive.set('#38BDF8');
          particleMat.emissiveIntensity = 0.35;
          particleMat.opacity = 0.55;
        }
        for (let i = 0; i < PARTICLE_COUNT; i++) {
          respawnParticle(particles[i], vfx, i);
          particles[i].age = (i / PARTICLE_COUNT) * particles[i].life;
        }
      }

      particleMesh.visible = vfx !== 'none';
      if (vfx !== 'none') {
        const grav =
          vfx === 'rock_shatter'
            ? -12.5
            : vfx === 'water_splash'
            ? -9.8
            : vfx === 'fire_embers' || vfx === 'charring_burn' || vfx === 'gas_smoke'
            ? 0.8
            : 0;
        const shouldAdvanceVfx = isExportFrame
          ? true
          : isTimelineActive
            ? timelinePlayingRef.current
            : st.playing;

        for (let i = 0; i < PARTICLE_COUNT; i++) {
          const p = particles[i];
          if (shouldAdvanceVfx) {
            p.age += dt;
            if (p.age >= p.life || p.y < 0.04) {
              respawnParticle(p, vfx, i);
            } else {
              p.vy += grav * dt;
              p.x += p.vx * dt;
              p.y += p.vy * dt;
              p.z += p.vz * dt;
            }
          }
          const lifeRatio = Math.max(0, 1 - p.age / p.life);
          const s =
            (vfx === 'gas_smoke'
              ? p.scale * (0.6 + (1 - lifeRatio) * 1.4)
              : vfx === 'rain_storm'
              ? 0.2
              : p.scale * lifeRatio) * activeVfxIntensity;

          _scratchObj.position.set(p.x, p.y, p.z);
          if (vfx === 'rain_storm') {
            _scratchObj.rotation.set(0, 0, -0.14);
            _scratchObj.scale.set(
              0.16 * activeVfxIntensity,
              4.6 * activeVfxIntensity,
              0.16 * activeVfxIntensity
            );
          } else {
            _scratchObj.rotation.set(p.age * p.rotSpeed, p.age * 1.4, 0);
            _scratchObj.scale.setScalar(Math.max(0.01, s));
          }
          _scratchObj.updateMatrix();
          particleMesh.setMatrixAt(i, _scratchObj.matrix);
        }
        particleMesh.instanceMatrix.needsUpdate = true;
      }

      renderPipeline(
        effectiveLighting.bloomEnabled,
        effectiveLighting.bloomStrength,
        effectiveLighting.bloomThreshold
      );
    };

    beginExportSessionRef.current = (width: number, height: number) => {
      if (disposed) return false;
      const curSize = renderer.getSize(new THREE.Vector2());
      exportSavedState = {
        width: curSize.x,
        height: curSize.y,
        pixelRatio: renderer.getPixelRatio(),
        aspect: camera.aspect,
        fov: camera.fov,
        camPos: camera.position.clone(),
        camTarget: orbitControls.target.clone(),
        ringVisible: selectionRing.visible,
        helperVisible: transformHelper.visible,
        gridVisible: gridHelper.visible,
      };
      isExportingRef.current = true;
      selectionRing.visible = false;
      transformHelper.visible = false;
      gridHelper.visible = false;
      renderer.setPixelRatio(1);
      renderer.setSize(width, height, false);
      if (composer) {
        composer.setPixelRatio(1);
        composer.setSize(width, height);
      }
      if (bloomPass) {
        bloomPass.resolution.set(width, height);
      }
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      return true;
    };

    renderExportFrameRef.current = (req: DeterministicFrameRenderRequest) => {
      if (disposed) return;
      renderSceneStep(req.dtSec, { timeSec: req.timeSec, dtSec: req.dtSec });
      const ctx2d = req.targetCanvas.getContext('2d');
      if (ctx2d) {
        ctx2d.clearRect(0, 0, req.width, req.height);
        ctx2d.drawImage(renderer.domElement, 0, 0, req.width, req.height);
      }
    };

    endExportSessionRef.current = () => {
      if (exportSavedState) {
        renderer.setPixelRatio(exportSavedState.pixelRatio);
        renderer.setSize(exportSavedState.width, exportSavedState.height, false);
        camera.aspect = exportSavedState.aspect;
        camera.fov = exportSavedState.fov;
        camera.position.copy(exportSavedState.camPos);
        orbitControls.target.copy(exportSavedState.camTarget);
        camera.updateProjectionMatrix();
        selectionRing.visible = exportSavedState.ringVisible;
        transformHelper.visible = exportSavedState.helperVisible;
        gridHelper.visible = exportSavedState.gridVisible;
        exportSavedState = null;
      }
      isExportingRef.current = false;
      handleResize();
    };

    const tick = () => {
      if (disposed) return;

      if (isExportingRef.current) {
        frameId = window.setTimeout(tick, 60);
        return;
      }

      const now = performance.now();
      const dt = Math.min(0.05, Math.max(0.001, (now - prevNow) / 1000));
      prevNow = now;

      renderSceneStep(dt);

      if (isSoftwareGl) {
        afterDraw(tick);
      } else {
        frameId = requestAnimationFrame(tick);
      }
    };

    tick();

    return () => {
      disposed = true;
      cancelAnimationFrame(frameId);
      clearTimeout(frameId);
      resizeObserver.disconnect();
      window.removeEventListener('resize', handleResize);
      renderer.domElement.removeEventListener('pointerdown', onPointerDown);
      renderer.domElement.removeEventListener('pointerup', onPointerUp);
      renderer.domElement.removeEventListener('webglcontextlost', onContextLost);
      renderer.domElement.removeEventListener('webglcontextrestored', onContextRestored);
      transformControls.detach();
      transformControls.dispose();
      orbitControls.dispose();
      for (const node of managedNodes.values()) {
        node.disposeContent();
      }
      managedNodes.clear();
      activeDiorama?.dispose();
      volumetricGodRays.dispose();
      composer?.dispose();
      composerRenderTarget?.dispose();
      sharedContactGeo.dispose();
      sharedContactMat.dispose();
      contactShadowTex.dispose();
      selectionRingGeo.dispose();
      selectionRingMat.dispose();
      gridHelper.dispose();
      particleGeo.dispose();
      particleMat.dispose();
      envTarget.dispose();
      renderer.dispose();
    };
  }, []);

  const selectedObj =
    stageState.sceneObjects.find((o) => o.id === stageState.selectedObjectId) ?? null;
  const activeCharObj =
    selectedObj?.kind === 'character'
      ? selectedObj
      : stageState.sceneObjects.find((o) => o.kind === 'character') ?? null;
  const activeLighting = LIGHTING_RIG_PRESETS[stageState.lightingPreset];
  const effectiveLighting = resolveEffectiveLightingRig(
    stageState.lightingPreset,
    stageState.lightingSettings
  );

  const updateLightingLive = (
    patch: Partial<StageLightingSettings>,
    recordHistory = false
  ) => {
    const base = createDefaultLightingSettings(
      stageState.lightingPreset,
      stageState.lightingSettings
    );
    const nextLighting: StageLightingSettings = {
      ...base,
      ...(stageState.lightingSettings ?? {}),
      ...patch,
    };
    onUpdateStage({ lightingSettings: nextLighting }, { recordHistory });
  };

  const beginSliderDrag = () => {
    if (!preDragSnapshotRef.current) {
      preDragSnapshotRef.current = stageState;
    }
  };

  const endSliderDrag = () => {
    if (preDragSnapshotRef.current) {
      onCommitHistorySnapshot(preDragSnapshotRef.current);
      preDragSnapshotRef.current = null;
    }
  };

  const updateActiveBoneLive = (key: keyof CustomBoneOffsets, val: number) => {
    if (!activeCharObj || activeCharObj.locked) return;
    onUpdateSceneObject(
      activeCharObj.id,
      { customBoneOffsets: { [key]: val } },
      { recordHistory: false }
    );
  };

  const updateActiveFaceLive = (patch: Partial<SceneObject>) => {
    if (!activeCharObj || activeCharObj.locked) return;
    onUpdateSceneObject(activeCharObj.id, patch, { recordHistory: false });
  };

  const handleSpawnCharacter = (charAsset: RobloxCharacterAsset) => {
    const pos = computeNextSpawnPosition(stageState.sceneObjects);
    const newObj: SceneObject = {
      id: `obj-char-${charAsset.id}-${Date.now().toString(36)}`,
      name: charAsset.name,
      kind: 'character',
      assetId: charAsset.id,
      position: pos,
      rotation: [0, 0, 0],
      scale: [1, 1, 1],
      visible: true,
      locked: false,
      expression: charAsset.defaultExpression,
      pose: charAsset.defaultPose,
      hairWind: 0.65,
      lookX: 0,
      lookY: 0,
      mouthOpen: 0,
      autoBlink: true,
      customBoneOffsets: {},
    };
    onAddSceneObject(newObj);
    onNotify(`Added ${charAsset.name} to 3D Stage.`);
  };

  const handleSpawnProp = (propId: ModularPropId) => {
    const meta = MODULAR_PROP_CATALOG.find((p) => p.id === propId);
    const pos = computeNextSpawnPosition(stageState.sceneObjects);
    const newObj: SceneObject = {
      id: `obj-prop-${propId}-${Date.now().toString(36)}`,
      name: meta?.label ?? propId,
      kind: 'prop',
      assetId: propId,
      position: pos,
      rotation: [0, 0, 0],
      scale: meta?.defaultScale ? [...meta.defaultScale] : [1, 1, 1],
      visible: true,
      locked: false,
    };
    onAddSceneObject(newObj);
    onNotify(`Placed ${newObj.name} on 3D Stage.`);
  };

  const setGizmo = (mode: GizmoMode) => {
    onUpdateStage({ gizmoMode: mode }, { recordHistory: false });
  };

  const applyWorkspaceLayout = (presetId: WorkspaceLayoutPresetId) => {
    const preset = WORKSPACE_LAYOUT_PRESETS[presetId];
    setActiveWorkspaceLayout(presetId);
    setOutlinerOpen(preset.outlinerOpen);
    setDockOpen(preset.dockOpen);
    if (preset.dockTab) {
      setDockTab(preset.dockTab);
    }
    setPoseEditorOpen(preset.poseEditorOpen);
    setTimelineExpanded(preset.timelineExpanded);
    setAspectPreset(preset.aspectPreset);
    setShowSafeZones(preset.showSafeZones);
    setShowThirdsGrid(preset.showSafeZones);
    if (presetId === 'zen') {
      timelineCameraOverrideRef.current = true;
      onUpdateTimeline({ ...timelineRef.current, timelineMode: true });
      setTimelinePlaying(true);
    } else if (presetId === 'director') {
      onUpdateTimeline({ ...timelineRef.current, timelineMode: true });
    }
    onNotify(`Workspace switched to ${preset.label}.`);
  };

  const handleJumpWorkflowStep = (stepId: WorkflowStepId) => {
    if (stepId === 'stage') {
      setOutlinerOpen(true);
      setTimelineExpanded(false);
      setDockOpen(true);
      setDockTab('cast');
      onNotify('Step 1: Stage & Cast — spawn characters, props, or pick a story set.');
    } else if (stepId === 'timeline') {
      setDockOpen(false);
      setTimelineExpanded(true);
      onUpdateTimeline({ ...timelineRef.current, timelineMode: true });
      onNotify('Step 2: Timeline & Acting — press K to keyframe camera and actor.');
    } else if (stepId === 'audio') {
      setDockOpen(false);
      setTimelineExpanded(true);
      setAspectPreset('9:16');
      setBurnInCaptions(true);
      onUpdateTimeline({ ...timelineRef.current, timelineMode: true });
      onNotify('Step 3: Audio & Captions — upload Voiceover/BGM and preview pop-word captions.');
    } else if (stepId === 'export') {
      setTimelinePlaying(false);
      setVideoExportOpen(true);
    }
  };

  const hasAudioLoaded = Boolean(
    loadedAudioTracks.voiceover || loadedAudioTracks.bgm || loadedAudioTracks.sfx
  );
  const activeWorkflowStep = deriveActiveWorkflowStep({
    videoExportOpen,
    timelineExpanded,
    timelineMode: timeline.timelineMode,
    hasAudioLoaded,
    aspectPreset,
    dockTab,
  });

  // Expose imperative actions to global App Command Palette (Ctrl+K)
  const bridgeHandlersRef = useRef<StageCommandBridge | null>(null);
  bridgeHandlersRef.current = {
    setAspectPreset: (preset) => {
      setAspectPreset(preset);
      onNotify(`Framing locked to ${ASPECT_RATIO_PRESETS[preset].shortLabel}.`);
    },
    toggleSafeZones: () => {
      const next = !(showSafeZones || showThirdsGrid);
      setShowSafeZones(next);
      setShowThirdsGrid(next);
      onNotify(next ? 'Shorts Safe-Zones & Rule-of-Thirds ON.' : 'Safe-Zone Guides OFF.');
    },
    openImportGlb: () => {
      glbInputRef.current?.click();
    },
    openBlenderLibrary: () => {
      setBlenderLibraryOpen(true);
    },
    openVideoExport: () => {
      setTimelinePlaying(false);
      setVideoExportOpen(true);
    },
    insertCameraKeyframe: () => {
      const cam = getViewportCameraRef.current?.();
      if (!cam) return;
      const result = captureCameraShotAtPlayhead(timelineRef.current, cam);
      onUpdateTimeline({ ...result.timeline, timelineMode: true });
      onNotify(`Inserted camera keyframe at ${result.timeline.currentTimeSec.toFixed(2)}s.`);
    },
    applyWorkspaceLayout,
    toggleTimeline: handleToggleTimelineExpanded,
    togglePlay: handleToggleTimelinePlay,
    toggleGodRays: () => {
      updateLightingLive({ godRaysEnabled: !effectiveLighting.godRaysEnabled }, true);
      onNotify(
        !effectiveLighting.godRaysEnabled
          ? 'Volumetric God-Rays enabled.'
          : 'Volumetric God-Rays disabled.'
      );
    },
    focusSelected: () => {
      timelineCameraOverrideRef.current = false;
      focusSelectedRef.current?.();
    },
    spawnFirstCharacter: () => {
      if (characters.length > 0) {
        handleSpawnCharacter(characters[0]);
      }
    },
    startAnimaticPlayback: (options) => {
      const targetAspect = options?.aspectPreset ?? '9:16';
      setAspectPreset(targetAspect);
      if (options?.expandTimeline !== false) {
        setDockOpen(false);
        setPoseEditorOpen(false);
        setTimelineExpanded(true);
      }
      setVideoExportOpen(false);
      liveTimeSecRef.current = 0;
      timelineCameraOverrideRef.current = true;
      setTimelinePlaying(true);
    },
    captureCleanFrameDataUrl: (width = 1280, height = 720, timeSec) => {
      const ok = beginExportSessionRef.current?.(width, height);
      if (!ok) return null;
      try {
        const snapCanvas = document.createElement('canvas');
        snapCanvas.width = width;
        snapCanvas.height = height;
        renderExportFrameRef.current?.({
          timeSec: timeSec ?? liveTimeSecRef.current,
          dtSec: 1 / 30,
          width,
          height,
          targetCanvas: snapCanvas,
          burnInCaptions: false,
        });
        return snapCanvas.toDataURL('image/png');
      } finally {
        endExportSessionRef.current?.();
      }
    },
    synthesizeAudioPreset: (presetId) => {
      handleSynthesizeAudioPreset(presetId);
    },
    generateAiVoiceover: () => handleGenerateAiVoiceover(),
  };

  useEffect(() => {
    if (!commandBridgeRef) return;
    commandBridgeRef.current = {
      setAspectPreset: (preset) => bridgeHandlersRef.current?.setAspectPreset(preset),
      toggleSafeZones: () => bridgeHandlersRef.current?.toggleSafeZones(),
      openImportGlb: () => bridgeHandlersRef.current?.openImportGlb(),
      openBlenderLibrary: () => bridgeHandlersRef.current?.openBlenderLibrary(),
      openVideoExport: () => bridgeHandlersRef.current?.openVideoExport(),
      insertCameraKeyframe: () => bridgeHandlersRef.current?.insertCameraKeyframe(),
      applyWorkspaceLayout: (preset) => bridgeHandlersRef.current?.applyWorkspaceLayout(preset),
      toggleTimeline: () => bridgeHandlersRef.current?.toggleTimeline(),
      togglePlay: () => bridgeHandlersRef.current?.togglePlay(),
      toggleGodRays: () => bridgeHandlersRef.current?.toggleGodRays(),
      focusSelected: () => bridgeHandlersRef.current?.focusSelected(),
      spawnFirstCharacter: () => bridgeHandlersRef.current?.spawnFirstCharacter(),
      startAnimaticPlayback: (options) => bridgeHandlersRef.current?.startAnimaticPlayback(options),
      captureCleanFrameDataUrl: (w, h, t) =>
        bridgeHandlersRef.current?.captureCleanFrameDataUrl(w, h, t) ?? null,
      synthesizeAudioPreset: (presetId) => bridgeHandlersRef.current?.synthesizeAudioPreset(presetId),
      generateAiVoiceover: () =>
        bridgeHandlersRef.current?.generateAiVoiceover() ?? Promise.resolve(false),
    };
    return () => {
      commandBridgeRef.current = null;
    };
  }, [commandBridgeRef]);

  return (
    <section
      className="relative flex h-full w-full overflow-hidden bg-[#0B0D11]"
      data-testid="roblox-3d-stage"
      data-stage-objects={stageState.sceneObjects.length}
      data-stage-selected={stageState.selectedObjectId ?? ''}
      data-stage-lighting={stageState.lightingPreset}
      data-stage-diorama={stageState.dioramaId}
      data-stage-vfx={stageState.vfx}
      data-stage-aspect={aspectPreset}
      data-timeline-expanded={String(timelineExpanded)}
      data-timeline-playing={String(timelinePlaying)}
      data-gizmo-mode={stageState.gizmoMode}
      data-snap-enabled={String(stageState.snapEnabled)}
    >
      {/* Hidden File Input for Custom .glb / .gltf Imports */}
      <input
        ref={glbInputRef}
        type="file"
        accept=".glb,.gltf"
        multiple
        className="hidden"
        aria-label="Import GLB or GLTF 3D model"
        onChange={(e) => {
          if (e.target.files && e.target.files.length > 0) {
            void handleImportGlbFiles(e.target.files);
            e.target.value = '';
          }
        }}
      />

      {/* Collapsible Roblox Studio Left Explorer / Outliner Rail (240px) */}
      <SceneOutliner
        open={outlinerOpen}
        onToggleOpen={() => setOutlinerOpen((v) => !v)}
        stageState={stageState}
        characters={characters}
        onSelectObject={(id) =>
          onUpdateStage({ selectedObjectId: id }, { recordHistory: false })
        }
        onAddCharacterObject={handleSpawnCharacter}
        onAddPropObject={handleSpawnProp}
        onTriggerImportGlb={() => glbInputRef.current?.click()}
        onOpenBlenderLibrary={() => setBlenderLibraryOpen(true)}
        onOpenAssetForge={onOpenAssetForge}
        onToggleVisible={(id) => {
          const cur = stageState.sceneObjects.find((o) => o.id === id);
          if (cur) onUpdateSceneObject(id, { visible: !cur.visible });
        }}
        onToggleLocked={(id) => {
          const cur = stageState.sceneObjects.find((o) => o.id === id);
          if (cur) onUpdateSceneObject(id, { locked: !cur.locked });
        }}
        onDuplicateObject={onDuplicateSceneObject}
        onDeleteObject={onDeleteSceneObject}
        onUpdateObject={(id, patch, opts) => onUpdateSceneObject(id, patch, opts)}
        onCommitHistorySnapshot={onCommitHistorySnapshot}
        onSelectDockSection={(sec) => {
          setDockOpen(true);
          setDockTab(sec);
          if (sec === 'motion') setPoseEditorOpen(true);
        }}
      />

      {/* Right Column: Compact Guided Workflow & Workspace Bar + 3D Viewport + Timeline */}
      <div className="flex min-w-0 flex-1 flex-col h-full overflow-hidden">
        {/* Guided 4-Step Production Workflow + Workspace Layout Presets Bar */}
        <div
          className={`flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-[#252B37] bg-[#0E1118] py-1.5 ${
            outlinerOpen ? 'px-3' : 'pl-[126px] pr-3'
          }`}
          data-testid="studio-ergonomics-bar"
        >
          <nav
            aria-label="Guided production workflow"
            data-testid="workflow-stepper"
            className="flex items-center gap-1 overflow-x-auto"
          >
            {WORKFLOW_STEPS.map((step, idx) => {
              const isActive = activeWorkflowStep === step.id;
              return (
                <React.Fragment key={step.id}>
                  <StudioTooltip
                    label={step.tooltip}
                    placement="bottom"
                    align={idx === 0 ? 'left' : 'center'}
                  >
                    <button
                      type="button"
                      data-testid={`workflow-step-${step.id}`}
                      aria-label={`Step ${step.stepNumber}: ${step.label}`}
                      aria-current={isActive ? 'step' : undefined}
                      title={step.tooltip}
                      onClick={() => handleJumpWorkflowStep(step.id)}
                      className={`inline-flex items-center gap-1.5 rounded-md px-2 py-1 text-[11px] font-medium transition-colors whitespace-nowrap cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 ${
                        isActive
                          ? 'bg-amber-500/15 text-amber-200 border border-amber-400/50'
                          : 'border border-transparent text-slate-300 hover:bg-slate-800/80 hover:text-white'
                      }`}
                    >
                      <span
                        className={`inline-flex h-4 w-4 items-center justify-center rounded-full font-mono text-[10px] font-bold ${
                          isActive
                            ? 'bg-amber-400 text-slate-950'
                            : 'bg-slate-800 text-slate-300'
                        }`}
                      >
                        {step.stepNumber}
                      </span>
                      <span className="hidden lg:inline">{step.label}</span>
                      <span className="lg:hidden">{step.shortLabel}</span>
                    </button>
                  </StudioTooltip>
                  {idx < WORKFLOW_STEPS.length - 1 && (
                    <span className="text-[11px] text-[#9CA3AF] select-none" aria-hidden="true">
                      →
                    </span>
                  )}
                </React.Fragment>
              );
            })}
          </nav>

          {/* Workspace Layout Preset Switcher */}
          <div
            role="radiogroup"
            aria-label="Workspace layout preset"
            data-testid="workspace-layout-switcher"
            className="flex items-center gap-1 rounded-md border border-[#252B37] bg-[#141821] p-0.5"
          >
            {(Object.keys(WORKSPACE_LAYOUT_PRESETS) as WorkspaceLayoutPresetId[]).map((presetId) => {
              const preset = WORKSPACE_LAYOUT_PRESETS[presetId];
              const isSelected = activeWorkspaceLayout === presetId;
              return (
                <StudioTooltip
                  key={presetId}
                  label={preset.description}
                  placement="bottom"
                  align="right"
                >
                  <button
                    type="button"
                    role="radio"
                    aria-checked={isSelected}
                    aria-label={`${preset.label} workspace layout`}
                    data-testid={`layout-btn-${presetId}`}
                    title={`${preset.label}: ${preset.description}`}
                    onClick={() => applyWorkspaceLayout(presetId)}
                    className={`rounded px-2 py-0.5 text-[11px] font-medium transition-colors whitespace-nowrap cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 ${
                      isSelected
                        ? 'bg-amber-500 text-slate-950 font-semibold'
                        : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                    }`}
                  >
                    {preset.label}
                  </button>
                </StudioTooltip>
              );
            })}
          </div>
        </div>

        {/* Main 3D Viewport Area (with Drag-and-Drop .GLB Support) */}
        <div
          className="relative min-h-0 flex-1 overflow-hidden"
          onDragOver={(e) => {
            e.preventDefault();
            if (!dragHovering) setDragHovering(true);
          }}
          onDragLeave={(e) => {
            if (!e.currentTarget.contains(e.relatedTarget as Node | null)) {
              setDragHovering(false);
            }
          }}
          onDrop={(e) => {
            e.preventDefault();
            setDragHovering(false);
            if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
              void handleImportGlbFiles(e.dataTransfer.files);
            }
          }}
        >
          {/* Isolated empty mount container for WebGLRenderer */}
          <div ref={mountRef} className="h-full w-full" />

        {dragHovering && (
          <div className="pointer-events-none absolute inset-3 z-30 flex items-center justify-center rounded-xl border-2 border-dashed border-amber-400 bg-[#0B0D12]/88">
            <div className="text-center">
              <Upload className="mx-auto h-7 w-7 text-amber-400" />
              <div className="mt-2 text-sm font-semibold text-slate-100">
                Drop .GLB / .GLTF 3D Model to Place on Stage
              </div>
              <div className="mt-1 text-xs text-slate-400">
                Auto-grounded to y = 0 with PBR shadows &amp; interactive transform gizmos
              </div>
            </div>
          </div>
        )}

        {webglLost && (
          <div className="absolute inset-0 z-30 flex items-center justify-center bg-[#0B0D11]">
            <div className="max-w-md px-6 text-center">
              <h2 className="text-lg font-semibold text-slate-100">WebGL Context Interrupted</h2>
              <p className="mt-2 text-sm text-slate-400">
                Your graphics driver reset the 3D viewport. Reload the page to restore the Roblox
                cinema stage.
              </p>
            </div>
          </div>
        )}

        {/* Top-Center Interactive Transform Gizmo Toolbar (solid obsidian, no backdrop-filter) */}
        <div className="pointer-events-none absolute top-3 inset-x-3 z-20 flex justify-center">
          <div
            role="toolbar"
            aria-label="3D Transform Gizmos"
            className="pointer-events-auto flex flex-wrap items-center gap-1 rounded-lg border border-slate-700/80 bg-[#11151E] px-2 py-1.5 shadow-xl"
          >
            {(
              [
                {
                  id: 'select',
                  label: 'Select',
                  tip: 'Select scene objects without gizmo handles',
                  keyHint: 'Q',
                  icon: MousePointer2,
                },
                {
                  id: 'translate',
                  label: 'Move',
                  tip: 'Move selected character or prop along X/Y/Z',
                  keyHint: 'W',
                  icon: Move,
                },
                {
                  id: 'rotate',
                  label: 'Rotate',
                  tip: 'Rotate selected character or prop',
                  keyHint: 'E',
                  icon: RotateCw,
                },
                {
                  id: 'scale',
                  label: 'Scale',
                  tip: 'Scale selected character or prop',
                  keyHint: 'R',
                  icon: Maximize2,
                },
              ] as const
            ).map((tool) => {
              const Icon = tool.icon;
              const active = stageState.gizmoMode === tool.id;
              return (
                <StudioTooltip
                  key={tool.id}
                  label={tool.tip}
                  shortcut={tool.keyHint}
                  placement="bottom"
                >
                  <button
                    type="button"
                    onClick={() => setGizmo(tool.id)}
                    aria-label={`${tool.label} tool (${tool.keyHint})`}
                    title={`${tool.label} — ${tool.tip} (${tool.keyHint})`}
                    aria-pressed={active}
                    className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium cursor-pointer transition-colors whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 ${
                      active
                        ? 'bg-amber-500 text-slate-950'
                        : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                    }`}
                  >
                    <Icon className="h-3.5 w-3.5" />
                    <span className="hidden md:inline">{tool.label}</span>
                    <span
                      className={`font-mono text-[10px] ${
                        active ? 'text-slate-900' : 'text-slate-400'
                      }`}
                    >
                      {tool.keyHint}
                    </span>
                  </button>
                </StudioTooltip>
              );
            })}

            <div className="mx-1 h-4 w-px bg-slate-700/80" />

            <StudioTooltip
              label="Snap transforms to 0.25m grid & 15° increments"
              shortcut="X"
              placement="bottom"
            >
              <button
                type="button"
                onClick={() =>
                  onUpdateStage(
                    { snapEnabled: !stageState.snapEnabled },
                    { recordHistory: false }
                  )
                }
                aria-label="Toggle grid snap"
                aria-pressed={stageState.snapEnabled}
                title="Toggle Snap-to-Grid 0.25m / 15° (X)"
                className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium cursor-pointer transition-colors whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 ${
                  stageState.snapEnabled
                    ? 'bg-sky-500/20 text-sky-300 border border-sky-500/40'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                }`}
              >
                <Grid3x3 className="h-3.5 w-3.5" />
                <span className="hidden lg:inline">Snap</span>
                <span className="font-mono text-[10px] text-slate-400">X</span>
              </button>
            </StudioTooltip>

            <StudioTooltip
              label="Frame camera smoothly on selected object"
              shortcut="F"
              placement="bottom"
            >
              <button
                type="button"
                onClick={() => focusSelectedRef.current?.()}
                disabled={!selectedObj}
                aria-label="Focus camera on selected object"
                title="Focus camera on selected object (F)"
                className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium text-slate-300 hover:bg-slate-800 hover:text-white disabled:opacity-35 cursor-pointer whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
              >
                <Crosshair className="h-3.5 w-3.5" />
                <span className="hidden lg:inline">Focus</span>
                <span className="font-mono text-[10px] text-slate-400">F</span>
              </button>
            </StudioTooltip>

            <div className="mx-1 h-4 w-px bg-slate-700/80" />

            <StudioTooltip label="Undo last scene edit" shortcut="Ctrl+Z" placement="bottom">
              <button
                type="button"
                onClick={onUndo}
                disabled={!canUndo}
                aria-label="Undo scene edit"
                title="Undo (Ctrl+Z)"
                className="inline-flex items-center rounded-md p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white disabled:opacity-30 cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
              >
                <Undo2 className="h-3.5 w-3.5" />
              </button>
            </StudioTooltip>
            <StudioTooltip label="Redo scene edit" shortcut="Ctrl+Shift+Z" placement="bottom">
              <button
                type="button"
                onClick={onRedo}
                disabled={!canRedo}
                aria-label="Redo scene edit"
                title="Redo (Ctrl+Shift+Z)"
                className="inline-flex items-center rounded-md p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white disabled:opacity-30 cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
              >
                <Redo2 className="h-3.5 w-3.5" />
              </button>
            </StudioTooltip>

            <StudioTooltip label="Delete selected object" shortcut="Del" placement="bottom">
              <button
                type="button"
                onClick={() => selectedObj && onDeleteSceneObject(selectedObj.id)}
                disabled={!selectedObj || selectedObj.locked}
                aria-label="Delete selected object"
                title="Delete Selected (Del)"
                className="inline-flex items-center rounded-md p-1.5 text-slate-300 hover:bg-rose-500/20 hover:text-rose-300 disabled:opacity-30 cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </StudioTooltip>

            <div className="mx-1 h-4 w-px bg-slate-700/80" />

            {/* Aspect Ratio Framing Lock Selector */}
            <label
              title="Lock viewport framing to Free, 9:16 Vertical Shorts, 16:9 Cinema, or 1:1 Square"
              className="inline-flex items-center gap-1 rounded-md border border-slate-700/80 bg-[#0B0D12] px-2 py-1 text-[11px] text-slate-200 focus-within:ring-2 focus-within:ring-amber-400"
            >
              <Frame className="h-3.5 w-3.5 text-amber-400" />
              <select
                aria-label="Viewport aspect ratio lock"
                value={aspectPreset}
                onChange={(e) => setAspectPreset(e.target.value as AspectRatioPreset)}
                className="bg-transparent text-[11px] font-medium text-slate-100 outline-none cursor-pointer"
              >
                {(Object.keys(ASPECT_RATIO_PRESETS) as AspectRatioPreset[]).map((ap) => (
                  <option key={ap} value={ap} className="bg-[#11151E] text-slate-100">
                    {ASPECT_RATIO_PRESETS[ap].shortLabel}
                  </option>
                ))}
              </select>
            </label>

            {/* Toggle Safe-Zones & Rule-of-Thirds Guides (G) */}
            <StudioTooltip
              label="Toggle Shorts Safe-Zones & Rule-of-Thirds grid"
              shortcut="G"
              placement="bottom"
            >
              <button
                type="button"
                onClick={() => {
                  const next = !(showSafeZones || showThirdsGrid);
                  setShowSafeZones(next);
                  setShowThirdsGrid(next);
                }}
                aria-label="Toggle Shorts safe-zones and rule-of-thirds guides"
                aria-pressed={showSafeZones || showThirdsGrid}
                title="Toggle Shorts Safe-Zones & Rule-of-Thirds Guides (G)"
                className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium cursor-pointer transition-colors whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 ${
                  showSafeZones || showThirdsGrid
                    ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                }`}
              >
                <LayoutGrid className="h-3.5 w-3.5" />
                <span className="hidden xl:inline">Safe Zones</span>
                <span className="font-mono text-[10px] text-slate-400">G</span>
              </button>
            </StudioTooltip>

            {/* Direct Video Export Modal Trigger */}
            <StudioTooltip
              label="Export animated video (.WebM or lossless PNG sequence .ZIP)"
              placement="bottom"
            >
              <button
                type="button"
                onClick={() => {
                  setTimelinePlaying(false);
                  setVideoExportOpen(true);
                }}
                aria-label="Open video export dialog"
                title="Export animated video (.WebM or lossless PNG sequence .ZIP)"
                className="inline-flex items-center gap-1.5 rounded-md bg-amber-500 px-2.5 py-1 text-[11px] font-semibold text-slate-950 hover:bg-amber-400 cursor-pointer whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
              >
                <Film className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Export Video</span>
              </button>
            </StudioTooltip>
          </div>
        </div>

        {/* Quiet Top-Right Scene Telemetry Readout */}
        {(() => {
          const liveLight = timeline.timelineMode
            ? evaluateLightingAtTime(timeline.lightingKeyframes, timeline.currentTimeSec)
            : null;
          const liveCam = timeline.timelineMode
            ? evaluateCameraAtTime(timeline.shots, timeline.currentTimeSec)
            : null;
          const displayKelvin = liveLight
            ? Math.round(liveLight.kelvin)
            : Math.round(effectiveLighting.kelvin);
          const displayFov = liveCam ? Math.round(liveCam.fov) : stageState.fov;
          return (
            <div className="pointer-events-none hidden 2xl:block absolute top-3 right-3 z-20">
              <div className="rounded-lg border border-slate-700/70 bg-[#11151E] px-3 py-1.5 text-[11px] font-mono tabular-nums text-slate-400">
                <span className="text-slate-200">{displayKelvin}K</span>
                <span className="mx-1.5">·</span>
                <span>FOV {displayFov}°</span>
                <span className="mx-1.5">·</span>
                <span>{stageState.sceneObjects.length} objs</span>
              </div>
            </div>
          );
        })()}

        {/* Aspect Ratio Framing Masks, Shorts Safe-Zones, Rule-of-Thirds & Live Pop-Word Captions */}
        <ViewportFramingOverlay
          aspectPreset={aspectPreset}
          showThirdsGrid={showThirdsGrid}
          showSafeZones={showSafeZones}
          activeCue={
            timeline.timelineMode
              ? evaluateCaptionAtTime(
                  timeline.captionCues,
                  timeline.currentTimeSec,
                  timeline.deadSilenceZones
                )
              : null
          }
          currentTimeSec={timeline.currentTimeSec}
          burnInCaptions={burnInCaptions}
          dockOpen={dockOpen}
        />

        {/* Collapsible Bottom Control Dock (Zero Viewport Occlusion, solid rgba surface) */}
        <div
          className={`pointer-events-none absolute inset-x-3 z-20 flex justify-center ${
            dockOpen ? 'bottom-3' : 'bottom-0'
          }`}
        >
          <div className="pointer-events-auto flex w-full max-w-[920px] flex-col items-center">
            <button
              type="button"
              onClick={() => setDockOpen((prev) => !prev)}
              aria-expanded={dockOpen}
              className="inline-flex items-center gap-1.5 rounded-t-lg border border-b-0 border-slate-700/80 bg-[#121620] px-3.5 py-1.5 text-xs font-medium text-slate-200 transition-colors hover:text-amber-300 cursor-pointer whitespace-nowrap"
            >
              {dockOpen ? (
                <ChevronDown className="h-3.5 w-3.5" />
              ) : (
                <ChevronUp className="h-3.5 w-3.5" />
              )}
              {dockOpen ? 'Hide Controls (H)' : 'Show Controls (H)'}
            </button>

            <div
              className={`w-full rounded-xl border border-slate-700/80 bg-[#11151E] px-4 py-3 shadow-2xl ${
                dockOpen ? 'block' : 'hidden'
              }`}
            >
              {/* Compact Dock Tab Strip + Transport */}
              <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-2.5">
                <div
                  role="tablist"
                  aria-label="Stage inspector tabs"
                  className="flex items-center gap-1 overflow-x-auto"
                >
                  {[
                    { id: 'lighting' as const, label: 'Lighting Shifts', icon: Sun },
                    { id: 'cast' as const, label: 'Spawn & Sets', icon: User },
                    { id: 'motion' as const, label: 'Face & Motion', icon: Sliders },
                    { id: 'vfx' as const, label: 'VFX Lab', icon: Flame },
                    { id: 'camera' as const, label: 'Camera & Export', icon: Camera },
                  ].map((t) => {
                    const Icon = t.icon;
                    const active = dockTab === t.id;
                    return (
                      <button
                        key={t.id}
                        type="button"
                        role="tab"
                        aria-selected={active}
                        aria-label={t.label}
                        title={`Switch inspector to ${t.label}`}
                        onClick={() => setDockTab(t.id)}
                        className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition-colors whitespace-nowrap shrink-0 cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 ${
                          active
                            ? 'bg-amber-500 text-slate-950'
                            : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                        }`}
                      >
                        <Icon className="h-3.5 w-3.5" />
                        {t.label}
                      </button>
                    );
                  })}
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <StudioTooltip
                    label={stageState.playing ? 'Pause idle stage animation' : 'Play idle stage animation'}
                  >
                    <button
                      type="button"
                      onClick={() =>
                        onUpdateStage({ playing: !stageState.playing }, { recordHistory: false })
                      }
                      aria-label={stageState.playing ? 'Pause animation' : 'Play animation'}
                      title={stageState.playing ? 'Pause idle animation' : 'Play idle animation'}
                      className="inline-flex items-center gap-1.5 rounded-md bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700 cursor-pointer whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
                    >
                      {stageState.playing ? (
                        <Pause className="h-3.5 w-3.5" />
                      ) : (
                        <Play className="h-3.5 w-3.5" />
                      )}
                      {stageState.playing ? 'Pause' : 'Play'}
                    </button>
                  </StudioTooltip>
                  <StudioTooltip label="Download current 3D viewport as PNG still">
                    <button
                      type="button"
                      onClick={() => exportShotRef.current?.()}
                      aria-label="Render viewport PNG still"
                      title="Download current viewport frame as PNG"
                      className="inline-flex items-center gap-1.5 rounded-md bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700 cursor-pointer whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
                    >
                      <Download className="h-3.5 w-3.5" />
                      Render PNG
                    </button>
                  </StudioTooltip>
                  <StudioTooltip label="Export Roblox Studio Luau scene script">
                    <button
                      type="button"
                      onClick={onExportLua}
                      aria-label="Export Roblox Luau script"
                      title="Export Roblox Studio Luau script for current scene"
                      className="inline-flex items-center gap-1.5 rounded-md bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-amber-300 hover:bg-slate-700 cursor-pointer whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
                    >
                      <Sparkles className="h-3.5 w-3.5" />
                      Export Luau
                    </button>
                  </StudioTooltip>
                </div>
              </div>

              {/* Dock Tab Body */}
              {dockTab === 'lighting' && (
                <div className="space-y-2">
                  {/* Quick Mood Presets Row */}
                  <div className="flex flex-wrap items-center justify-between gap-1.5">
                    <div className="flex flex-wrap items-center gap-1">
                      {(Object.keys(LIGHTING_RIG_PRESETS) as LightingPresetId[]).map((presetId) => {
                        const p = LIGHTING_RIG_PRESETS[presetId];
                        const selected = stageState.lightingPreset === presetId;
                        return (
                          <button
                            key={presetId}
                            type="button"
                            onClick={() => onUpdateStage({ lightingPreset: presetId })}
                            className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-[11px] font-medium transition-colors cursor-pointer whitespace-nowrap ${
                              selected
                                ? 'border-amber-400 bg-amber-500/15 text-amber-200'
                                : 'border-slate-800 bg-slate-900/80 text-slate-300 hover:border-slate-600'
                            }`}
                          >
                            <span
                              className="h-2 w-2 shrink-0 rounded-full"
                              style={{ backgroundColor: p.keyColorHex }}
                            />
                            {p.label}
                            <span className="font-mono text-[10px] text-slate-400 tabular-nums">
                              {p.kelvin}K
                            </span>
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  {/* Live Manual Lighting & Atmosphere Sliders */}
                  <div
                    data-testid="manual-lighting-inspector"
                    className="grid grid-cols-3 gap-x-4 gap-y-1.5 border-t border-slate-800 pt-2 text-[10px]"
                  >
                    <label className="flex flex-col gap-1">
                      <span className="flex items-center justify-between text-slate-400">
                        <span className="inline-flex items-center gap-1.5">
                          <span
                            className="h-2.5 w-2.5 rounded-full border border-white/25"
                            style={{ backgroundColor: effectiveLighting.keyColorHex }}
                          />
                          Color Temp
                        </span>
                        <span
                          data-testid="lighting-kelvin-readout"
                          className="font-mono text-amber-200 tabular-nums"
                        >
                          {Math.round(effectiveLighting.kelvin)}K
                        </span>
                      </span>
                      <input
                        type="range"
                        aria-label="Color Temperature"
                        title="Adjust key light color temperature from warm tungsten (1800K) to icy moonlight (10000K)"
                        data-testid="slider-kelvin"
                        min={1800}
                        max={10000}
                        step={100}
                        value={effectiveLighting.kelvin}
                        onPointerDown={beginSliderDrag}
                        onPointerUp={endSliderDrag}
                        onKeyUp={endSliderDrag}
                        onChange={(e) => updateLightingLive({ kelvin: Number(e.target.value) })}
                        className="w-full accent-amber-500 cursor-pointer"
                      />
                    </label>

                    <label className="flex flex-col gap-1">
                      <span className="flex items-center justify-between text-slate-300">
                        <span>Sun Elevation</span>
                        <span className="font-mono text-slate-200 tabular-nums">
                          {Math.round(effectiveLighting.sunElevationDeg)}°
                        </span>
                      </span>
                      <input
                        type="range"
                        aria-label="Sun Elevation"
                        title="Raise or lower sun height above the horizon (5° to 85°)"
                        data-testid="slider-sun-elevation"
                        min={5}
                        max={85}
                        step={1}
                        value={effectiveLighting.sunElevationDeg}
                        onPointerDown={beginSliderDrag}
                        onPointerUp={endSliderDrag}
                        onKeyUp={endSliderDrag}
                        onChange={(e) =>
                          updateLightingLive({ sunElevationDeg: Number(e.target.value) })
                        }
                        className="w-full accent-amber-500 cursor-pointer"
                      />
                    </label>

                    <label className="flex flex-col gap-1">
                      <span className="flex items-center justify-between text-slate-300">
                        <span>Sun Azimuth</span>
                        <span className="font-mono text-slate-200 tabular-nums">
                          {Math.round(effectiveLighting.sunAzimuthDeg)}°
                        </span>
                      </span>
                      <input
                        type="range"
                        aria-label="Sun Azimuth"
                        title="Orbit key light direction around the stage (0° to 360°)"
                        data-testid="slider-sun-azimuth"
                        min={0}
                        max={360}
                        step={5}
                        value={effectiveLighting.sunAzimuthDeg}
                        onPointerDown={beginSliderDrag}
                        onPointerUp={endSliderDrag}
                        onKeyUp={endSliderDrag}
                        onChange={(e) =>
                          updateLightingLive({ sunAzimuthDeg: Number(e.target.value) })
                        }
                        className="w-full accent-amber-500 cursor-pointer"
                      />
                    </label>

                    <label className="flex flex-col gap-1">
                      <span className="flex items-center justify-between text-slate-300">
                        <span>Key Light</span>
                        <span className="font-mono text-slate-200 tabular-nums">
                          {effectiveLighting.keyIntensity.toFixed(1)}
                        </span>
                      </span>
                      <input
                        type="range"
                        aria-label="Key Light Intensity"
                        title="Primary directional key light brightness"
                        min={0}
                        max={6}
                        step={0.1}
                        value={effectiveLighting.keyIntensity}
                        onPointerDown={beginSliderDrag}
                        onPointerUp={endSliderDrag}
                        onKeyUp={endSliderDrag}
                        onChange={(e) =>
                          updateLightingLive({ keyIntensity: Number(e.target.value) })
                        }
                        className="w-full accent-amber-500 cursor-pointer"
                      />
                    </label>

                    <label className="flex flex-col gap-1">
                      <span className="flex items-center justify-between text-slate-300">
                        <span>Fill Light</span>
                        <span className="font-mono text-slate-200 tabular-nums">
                          {effectiveLighting.fillIntensity.toFixed(2)}
                        </span>
                      </span>
                      <input
                        type="range"
                        aria-label="Fill Light Intensity"
                        title="Ambient hemisphere fill light lifting shadows"
                        min={0}
                        max={3}
                        step={0.05}
                        value={effectiveLighting.fillIntensity}
                        onPointerDown={beginSliderDrag}
                        onPointerUp={endSliderDrag}
                        onKeyUp={endSliderDrag}
                        onChange={(e) =>
                          updateLightingLive({ fillIntensity: Number(e.target.value) })
                        }
                        className="w-full accent-amber-500 cursor-pointer"
                      />
                    </label>

                    <label className="flex flex-col gap-1">
                      <span className="flex items-center justify-between text-slate-300">
                        <span>Rim Light</span>
                        <span className="font-mono text-slate-200 tabular-nums">
                          {effectiveLighting.rimIntensity.toFixed(1)}
                        </span>
                      </span>
                      <input
                        type="range"
                        aria-label="Rim Light Intensity"
                        title="Backlight rim intensity separating characters from background"
                        min={0}
                        max={5}
                        step={0.1}
                        value={effectiveLighting.rimIntensity}
                        onPointerDown={beginSliderDrag}
                        onPointerUp={endSliderDrag}
                        onKeyUp={endSliderDrag}
                        onChange={(e) =>
                          updateLightingLive({ rimIntensity: Number(e.target.value) })
                        }
                        className="w-full accent-amber-500 cursor-pointer"
                      />
                    </label>

                    <label className="flex flex-col gap-1">
                      <span className="flex items-center justify-between text-slate-300">
                        <span>Exposure</span>
                        <span className="font-mono text-slate-200 tabular-nums">
                          {effectiveLighting.exposure.toFixed(2)}
                        </span>
                      </span>
                      <input
                        type="range"
                        aria-label="Exposure"
                        title="ACES Filmic tone mapping exposure"
                        min={0.4}
                        max={2.0}
                        step={0.05}
                        value={effectiveLighting.exposure}
                        onPointerDown={beginSliderDrag}
                        onPointerUp={endSliderDrag}
                        onKeyUp={endSliderDrag}
                        onChange={(e) => updateLightingLive({ exposure: Number(e.target.value) })}
                        className="w-full accent-amber-500 cursor-pointer"
                      />
                    </label>

                    <label className="flex flex-col gap-1">
                      <span className="flex items-center justify-between text-slate-300">
                        <span>Fog Density</span>
                        <span className="font-mono text-slate-200 tabular-nums">
                          {effectiveLighting.fogDensity.toFixed(3)}
                        </span>
                      </span>
                      <input
                        type="range"
                        aria-label="Fog Density"
                        title="Atmospheric fog haze thickness"
                        min={0}
                        max={0.08}
                        step={0.002}
                        value={effectiveLighting.fogDensity}
                        onPointerDown={beginSliderDrag}
                        onPointerUp={endSliderDrag}
                        onKeyUp={endSliderDrag}
                        onChange={(e) =>
                          updateLightingLive({ fogDensity: Number(e.target.value) })
                        }
                        className="w-full accent-amber-500 cursor-pointer"
                      />
                    </label>

                    <label className="flex flex-col gap-1">
                      <span className="flex items-center justify-between text-slate-300">
                        <span>Shadow Softness</span>
                        <span className="font-mono text-slate-200 tabular-nums">
                          {effectiveLighting.shadowSoftness.toFixed(1)}
                        </span>
                      </span>
                      <input
                        type="range"
                        aria-label="Shadow Softness"
                        title="Shadow edge blur radius from crisp sunlight to soft overcast"
                        min={0}
                        max={10}
                        step={0.5}
                        value={effectiveLighting.shadowSoftness}
                        onPointerDown={beginSliderDrag}
                        onPointerUp={endSliderDrag}
                        onKeyUp={endSliderDrag}
                        onChange={(e) =>
                          updateLightingLive({ shadowSoftness: Number(e.target.value) })
                        }
                        className="w-full accent-amber-500 cursor-pointer"
                      />
                    </label>
                  </div>

                  {/* Volumetric God-Rays & Selective Cinema Bloom Row */}
                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 pt-2 text-[11px]">
                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        data-testid="toggle-god-rays"
                        aria-pressed={effectiveLighting.godRaysEnabled}
                        onClick={() =>
                          updateLightingLive(
                            { godRaysEnabled: !effectiveLighting.godRaysEnabled },
                            true
                          )
                        }
                        className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 font-medium cursor-pointer transition-colors whitespace-nowrap ${
                          effectiveLighting.godRaysEnabled
                            ? 'border-amber-400 bg-amber-500/20 text-amber-200'
                            : 'border-slate-700 bg-slate-900/80 text-slate-300 hover:border-slate-500'
                        }`}
                      >
                        <Sun className="h-3.5 w-3.5" />
                        Volumetric God-Rays: {effectiveLighting.godRaysEnabled ? 'ON' : 'OFF'}
                      </button>

                      <button
                        type="button"
                        data-testid="toggle-bloom"
                        aria-pressed={effectiveLighting.bloomEnabled}
                        onClick={() =>
                          updateLightingLive(
                            { bloomEnabled: !effectiveLighting.bloomEnabled },
                            true
                          )
                        }
                        className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 font-medium cursor-pointer transition-colors whitespace-nowrap ${
                          effectiveLighting.bloomEnabled
                            ? 'border-sky-400 bg-sky-500/20 text-sky-200'
                            : 'border-slate-700 bg-slate-900/80 text-slate-300 hover:border-slate-500'
                        }`}
                      >
                        <Sparkles className="h-3.5 w-3.5" />
                        Cinema Bloom: {effectiveLighting.bloomEnabled ? 'ON' : 'OFF'}
                      </button>

                      {effectiveLighting.bloomEnabled && (
                        <div className="flex flex-wrap items-center gap-3 pl-1">
                          <label className="inline-flex items-center gap-1.5 text-slate-400">
                            <span>Strength</span>
                            <input
                              type="range"
                              aria-label="Bloom Strength"
                              min={0}
                              max={1.5}
                              step={0.05}
                              value={effectiveLighting.bloomStrength}
                              onPointerDown={beginSliderDrag}
                              onPointerUp={endSliderDrag}
                              onKeyUp={endSliderDrag}
                              onChange={(e) =>
                                updateLightingLive({ bloomStrength: Number(e.target.value) })
                              }
                              className="w-20 accent-sky-400 cursor-pointer"
                            />
                            <span className="font-mono text-slate-200 tabular-nums">
                              {effectiveLighting.bloomStrength.toFixed(2)}
                            </span>
                          </label>

                          <label className="inline-flex items-center gap-1.5 text-slate-400">
                            <span>Threshold</span>
                            <input
                              type="range"
                              aria-label="Bloom Threshold"
                              min={0.2}
                              max={1.4}
                              step={0.05}
                              value={effectiveLighting.bloomThreshold}
                              onPointerDown={beginSliderDrag}
                              onPointerUp={endSliderDrag}
                              onKeyUp={endSliderDrag}
                              onChange={(e) =>
                                updateLightingLive({ bloomThreshold: Number(e.target.value) })
                              }
                              className="w-20 accent-sky-400 cursor-pointer"
                            />
                            <span className="font-mono text-slate-200 tabular-nums">
                              {effectiveLighting.bloomThreshold.toFixed(2)}
                            </span>
                          </label>
                        </div>
                      )}

                      {isSoftwareGlRuntime && (
                        <span className="text-[10px] text-slate-400">
                          (Bloom auto-bypassed on Software WebGL)
                        </span>
                      )}
                    </div>

                    <button
                      type="button"
                      onClick={() =>
                        onUpdateStage({
                          lightingSettings: createDefaultLightingSettings(
                            stageState.lightingPreset,
                            stageState.lightingSettings
                          ),
                        })
                      }
                      className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-900/80 px-2.5 py-1 text-[11px] font-medium text-slate-300 hover:border-slate-500 hover:text-white cursor-pointer whitespace-nowrap"
                    >
                      <RotateCcw className="h-3 w-3" />
                      Reset Rig
                    </button>
                  </div>
                </div>
              )}

              {dockTab === 'cast' && (
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="mr-1 text-[11px] font-medium text-slate-400">
                      + Character:
                    </span>
                    {characters.map((ch) => (
                      <button
                        key={ch.id}
                        type="button"
                        onClick={() => handleSpawnCharacter(ch)}
                        className="rounded-md border border-slate-800 bg-slate-900/80 px-2.5 py-1 text-xs font-medium text-slate-200 transition-colors hover:border-amber-400 hover:text-amber-200 cursor-pointer whitespace-nowrap"
                      >
                        + {ch.name.split(' (')[0]}
                      </button>
                    ))}
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800/80 pt-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="mr-1 text-[11px] font-medium text-slate-400">
                        Story Set:
                      </span>
                      {DIORAMA_OPTIONS.map((d) => (
                        <button
                          key={d.id}
                          type="button"
                          data-testid={`diorama-btn-${d.id}`}
                          onClick={() => {
                            const isDryOrIndoorSet =
                              d.id === 'wooden_interior_room' ||
                              d.id === 'suburban_town_street' ||
                              d.id === 'stone_courtyard' ||
                              d.id === 'arctic_pine_forest';
                            onUpdateStage({
                              dioramaId: d.id,
                              ...(isDryOrIndoorSet && stageState.vfx === 'rain_storm'
                                ? { vfx: 'none' }
                                : {}),
                            });
                          }}
                          className={`rounded-md border px-2.5 py-1 text-xs font-medium transition-colors cursor-pointer whitespace-nowrap ${
                            stageState.dioramaId === d.id
                              ? 'border-sky-400 bg-sky-500/15 text-sky-200'
                              : 'border-slate-800 bg-slate-900/80 text-slate-300 hover:border-slate-600'
                          }`}
                        >
                          {d.label}
                        </button>
                      ))}
                    </div>

                    {stageState.dioramaId === 'arctic_pine_forest' && (
                      <button
                        type="button"
                        data-testid="toggle-arctic-cabin"
                        aria-pressed={effectiveLighting.arcticCabinEnabled}
                        onClick={() =>
                          updateLightingLive(
                            { arcticCabinEnabled: !effectiveLighting.arcticCabinEnabled },
                            true
                          )
                        }
                        className={`rounded-md border px-2.5 py-1 text-xs font-medium transition-colors cursor-pointer whitespace-nowrap ${
                          effectiveLighting.arcticCabinEnabled
                            ? 'border-amber-400 bg-amber-500/20 text-amber-200'
                            : 'border-slate-700 bg-slate-900/80 text-slate-300 hover:border-slate-500'
                        }`}
                      >
                        Finnish Log Cabin: {effectiveLighting.arcticCabinEnabled ? 'ON' : 'OFF'}
                      </button>
                    )}
                  </div>
                </div>
              )}

              {dockTab === 'motion' && (
                <div className="space-y-2.5">
                  {/* Row 1: 10 Expressions + Auto-Blink + Hair Flow */}
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-[11px] font-medium text-slate-400">
                      Face ({activeCharObj ? activeCharObj.name.split(' (')[0] : 'Active'}):
                    </span>
                    <div className="flex flex-wrap items-center gap-1">
                      {EXPRESSION_OPTIONS.map((ex) => {
                        const curExpr = activeCharObj?.expression ?? stageState.expression;
                        return (
                          <button
                            key={ex.id}
                            type="button"
                            onClick={() => {
                              if (activeCharObj) {
                                onUpdateSceneObject(activeCharObj.id, { expression: ex.id });
                              } else {
                                onUpdateStage({ expression: ex.id });
                              }
                            }}
                            className={`rounded-md border px-2 py-1 text-[11px] font-medium cursor-pointer whitespace-nowrap ${
                              curExpr === ex.id
                                ? 'border-amber-400 bg-amber-500/15 text-amber-200'
                                : 'border-slate-800 bg-slate-900/80 text-slate-300 hover:border-slate-600'
                            }`}
                          >
                            {ex.label}
                          </button>
                        );
                      })}
                    </div>

                    <div className="flex items-center gap-2 ml-auto">
                      <button
                        type="button"
                        onClick={() => {
                          if (!activeCharObj) return;
                          onUpdateSceneObject(activeCharObj.id, {
                            autoBlink: activeCharObj.autoBlink === false ? true : false,
                          });
                        }}
                        aria-pressed={activeCharObj?.autoBlink !== false}
                        title="Toggle automatic natural blinking every 2.8–4.2s"
                        className={`inline-flex items-center gap-1 rounded-md border px-2 py-1 text-[11px] font-medium cursor-pointer whitespace-nowrap ${
                          activeCharObj?.autoBlink !== false
                            ? 'border-emerald-500/50 bg-emerald-500/15 text-emerald-200'
                            : 'border-slate-700 bg-slate-900 text-slate-400 hover:text-slate-200'
                        }`}
                      >
                        {activeCharObj?.autoBlink !== false ? (
                          <Eye className="h-3 w-3" />
                        ) : (
                          <EyeOff className="h-3 w-3" />
                        )}
                        Auto-Blink
                      </button>

                      <div className="flex items-center gap-1.5">
                        <label
                          htmlFor="hair-wind-slider"
                          className="text-[11px] font-medium text-slate-300 whitespace-nowrap"
                        >
                          Hair
                        </label>
                        <input
                          id="hair-wind-slider"
                          type="range"
                          aria-label="Hair wind flow intensity"
                          title="Control secondary hair wind motion on selected character"
                          min={0}
                          max={1}
                          step={0.05}
                          value={activeCharObj?.hairWind ?? stageState.hairWind}
                          onPointerDown={beginSliderDrag}
                          onPointerUp={endSliderDrag}
                          onKeyUp={endSliderDrag}
                          onChange={(e) => {
                            const val = Number(e.target.value);
                            if (activeCharObj) {
                              onUpdateSceneObject(
                                activeCharObj.id,
                                { hairWind: val },
                                { recordHistory: false }
                              );
                            } else {
                              onUpdateStage({ hairWind: val }, { recordHistory: false });
                            }
                          }}
                          className="w-20 accent-amber-500 cursor-pointer"
                        />
                      </div>
                    </div>
                  </div>

                  {/* Row 2: Limb Pose Presets + Collapsible Manual R15 Pose Editor Trigger */}
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1">
                      <span className="mr-1 text-[11px] font-medium text-slate-400">
                        Limb Pose:
                      </span>
                      {POSE_OPTIONS.map((p) => {
                        const curPose = activeCharObj?.pose ?? stageState.pose;
                        return (
                          <button
                            key={p.id}
                            type="button"
                            onClick={() => {
                              if (activeCharObj) {
                                onUpdateSceneObject(activeCharObj.id, { pose: p.id });
                              } else {
                                onUpdateStage({ pose: p.id });
                              }
                            }}
                            className={`rounded-md border px-2 py-1 text-[11px] font-medium cursor-pointer whitespace-nowrap ${
                              curPose === p.id
                                ? 'border-sky-400 bg-sky-500/15 text-sky-200'
                                : 'border-slate-800 bg-slate-900/80 text-slate-300 hover:border-slate-600'
                            }`}
                          >
                            {p.label}
                          </button>
                        );
                      })}
                    </div>

                    <button
                      type="button"
                      onClick={() => setPoseEditorOpen((v) => !v)}
                      aria-expanded={poseEditorOpen}
                      data-testid="toggle-manual-pose-editor"
                      className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-[11px] font-semibold cursor-pointer whitespace-nowrap ${
                        poseEditorOpen
                          ? 'border-amber-400 bg-amber-500/20 text-amber-200'
                          : 'border-slate-700 bg-slate-800/90 text-slate-200 hover:border-amber-400/60'
                      }`}
                    >
                      <Sliders className="h-3 w-3" />
                      Manual R15 Pose Editor
                      {poseEditorOpen ? (
                        <ChevronDown className="h-3 w-3" />
                      ) : (
                        <ChevronUp className="h-3 w-3" />
                      )}
                    </button>
                  </div>

                  {/* Collapsible Manual R15 Joint + Gaze + Mouth Pose Editor */}
                  {poseEditorOpen && activeCharObj && (
                    <div
                      data-testid="manual-r15-pose-editor"
                      className="rounded-lg border border-slate-700/80 bg-[#0D1017] p-2.5 space-y-2 max-h-[210px] overflow-y-auto"
                    >
                      {/* Preset Actions Bar: Save Custom Pose + Reset Pose + Saved Presets */}
                      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <input
                            type="text"
                            value={customPoseName}
                            onChange={(e) => setCustomPoseName(e.target.value)}
                            placeholder="Custom pose name..."
                            aria-label="Custom pose name"
                            className="w-36 rounded border border-slate-700 bg-[#141821] px-2 py-1 text-[11px] text-slate-100 placeholder:text-slate-400"
                          />
                          <button
                            type="button"
                            onClick={() => {
                              const preset = createCustomPosePreset(
                                customPoseName || `Pose ${customPoses.length + 1}`,
                                activeCharObj
                              );
                              onSaveCustomPose(preset);
                              setCustomPoseName('');
                            }}
                            className="inline-flex items-center gap-1 rounded bg-amber-500 px-2.5 py-1 text-[11px] font-semibold text-slate-950 hover:bg-amber-400 cursor-pointer whitespace-nowrap"
                          >
                            <Save className="h-3 w-3" />
                            Save Custom Pose
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              onUpdateSceneObject(
                                activeCharObj.id,
                                resetCharacterPosePatch(),
                                { recordHistory: true, replaceBones: true }
                              );
                              onNotify(`Reset manual pose on ${activeCharObj.name.split(' (')[0]}.`);
                            }}
                            className="inline-flex items-center gap-1 rounded border border-slate-700 bg-[#141821] px-2.5 py-1 text-[11px] font-medium text-slate-300 hover:border-slate-500 hover:text-white cursor-pointer whitespace-nowrap"
                          >
                            <RotateCcw className="h-3 w-3" />
                            Reset Pose
                          </button>
                        </div>

                        {customPoses.length > 0 && (
                          <div className="flex flex-wrap items-center gap-1">
                            {customPoses.map((preset) => (
                              <div
                                key={preset.id}
                                className="inline-flex items-center rounded border border-slate-700/80 bg-[#151A25] text-[11px]"
                              >
                                <button
                                  type="button"
                                  onClick={() => {
                                    onUpdateSceneObject(
                                      activeCharObj.id,
                                      {
                                        customBoneOffsets: { ...preset.bones },
                                        ...(preset.expression ? { expression: preset.expression } : {}),
                                        lookX: preset.lookX ?? 0,
                                        lookY: preset.lookY ?? 0,
                                        mouthOpen: preset.mouthOpen ?? 0,
                                      },
                                      { recordHistory: true, replaceBones: true }
                                    );
                                    onNotify(`Applied pose "${preset.name}".`);
                                  }}
                                  className="px-2 py-0.5 text-slate-200 hover:text-amber-300 cursor-pointer"
                                >
                                  {preset.name}
                                </button>
                                <button
                                  type="button"
                                  aria-label={`Delete pose ${preset.name}`}
                                  onClick={() => onDeleteCustomPose(preset.id)}
                                  className="px-1 py-0.5 text-slate-400 hover:text-rose-300 cursor-pointer"
                                >
                                  <X className="h-2.5 w-2.5" />
                                </button>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>

                      {/* Sliders Grid (6 clean groups) */}
                      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-[10px]">
                        {/* Group 1: Head (Pitch / Yaw / Roll) */}
                        <div className="space-y-1.5 rounded border border-slate-800 bg-[#11151E] p-2">
                          <div className="font-semibold uppercase tracking-wider text-slate-400">
                            Head (Neck)
                          </div>
                          {(
                            [
                              ['headPitch', 'Pitch', -0.9, 0.9],
                              ['headYaw', 'Yaw', -1.2, 1.2],
                              ['headRoll', 'Roll', -0.7, 0.7],
                            ] as const
                          ).map(([key, label, min, max]) => {
                            const val = activeCharObj.customBoneOffsets?.[key] ?? 0;
                            return (
                              <label key={key} className="flex flex-col gap-0.5">
                                <span className="flex justify-between text-slate-400">
                                  <span>{label}</span>
                                  <span className="font-mono text-slate-200 tabular-nums">
                                    {Math.round((val * 180) / Math.PI)}°
                                  </span>
                                </span>
                                <input
                                  type="range"
                                  aria-label={`Head ${label}`}
                                  min={min}
                                  max={max}
                                  step={0.04}
                                  disabled={activeCharObj.locked}
                                  value={val}
                                  onPointerDown={beginSliderDrag}
                                  onPointerUp={endSliderDrag}
                                  onKeyUp={endSliderDrag}
                                  onChange={(e) => updateActiveBoneLive(key, Number(e.target.value))}
                                  className="w-full accent-amber-500 cursor-pointer"
                                />
                              </label>
                            );
                          })}
                        </div>

                        {/* Group 2: Torso (Waist Lean / Twist) + Eyes & Mouth */}
                        <div className="space-y-1.5 rounded border border-slate-800 bg-[#11151E] p-2">
                          <div className="font-semibold uppercase tracking-wider text-slate-400">
                            Torso &amp; Gaze
                          </div>
                          {(
                            [
                              ['waistPitch', 'Torso Lean', -0.7, 0.95],
                              ['waistYaw', 'Torso Twist', -1.0, 1.0],
                            ] as const
                          ).map(([key, label, min, max]) => {
                            const val = activeCharObj.customBoneOffsets?.[key] ?? 0;
                            return (
                              <label key={key} className="flex flex-col gap-0.5">
                                <span className="flex justify-between text-slate-400">
                                  <span>{label}</span>
                                  <span className="font-mono text-slate-200 tabular-nums">
                                    {Math.round((val * 180) / Math.PI)}°
                                  </span>
                                </span>
                                <input
                                  type="range"
                                  aria-label={label}
                                  min={min}
                                  max={max}
                                  step={0.04}
                                  disabled={activeCharObj.locked}
                                  value={val}
                                  onPointerDown={beginSliderDrag}
                                  onPointerUp={endSliderDrag}
                                  onKeyUp={endSliderDrag}
                                  onChange={(e) => updateActiveBoneLive(key, Number(e.target.value))}
                                  className="w-full accent-amber-500 cursor-pointer"
                                />
                              </label>
                            );
                          })}
                          <label className="flex flex-col gap-0.5">
                            <span className="flex justify-between text-slate-400">
                              <span>Eye Look X</span>
                              <span className="font-mono text-slate-200 tabular-nums">
                                {(activeCharObj.lookX ?? 0).toFixed(2)}
                              </span>
                            </span>
                            <input
                              type="range"
                              aria-label="Eye Look X"
                              min={-1}
                              max={1}
                              step={0.05}
                              disabled={activeCharObj.locked}
                              value={activeCharObj.lookX ?? 0}
                              onPointerDown={beginSliderDrag}
                              onPointerUp={endSliderDrag}
                              onKeyUp={endSliderDrag}
                              onChange={(e) =>
                                updateActiveFaceLive({ lookX: Number(e.target.value) })
                              }
                              className="w-full accent-sky-400 cursor-pointer"
                            />
                          </label>
                        </div>

                        {/* Group 3: Eye Look Y + Mouth Open */}
                        <div className="space-y-1.5 rounded border border-slate-800 bg-[#11151E] p-2">
                          <div className="font-semibold uppercase tracking-wider text-slate-400">
                            Eye Y &amp; Mouth
                          </div>
                          <label className="flex flex-col gap-0.5">
                            <span className="flex justify-between text-slate-400">
                              <span>Eye Look Y</span>
                              <span className="font-mono text-slate-200 tabular-nums">
                                {(activeCharObj.lookY ?? 0).toFixed(2)}
                              </span>
                            </span>
                            <input
                              type="range"
                              aria-label="Eye Look Y"
                              min={-1}
                              max={1}
                              step={0.05}
                              disabled={activeCharObj.locked}
                              value={activeCharObj.lookY ?? 0}
                              onPointerDown={beginSliderDrag}
                              onPointerUp={endSliderDrag}
                              onKeyUp={endSliderDrag}
                              onChange={(e) =>
                                updateActiveFaceLive({ lookY: Number(e.target.value) })
                              }
                              className="w-full accent-sky-400 cursor-pointer"
                            />
                          </label>
                          <label className="flex flex-col gap-0.5">
                            <span className="flex justify-between text-slate-400">
                              <span>Mouth Open</span>
                              <span className="font-mono text-slate-200 tabular-nums">
                                {Math.round((activeCharObj.mouthOpen ?? 0) * 100)}%
                              </span>
                            </span>
                            <input
                              type="range"
                              aria-label="Mouth Open"
                              min={0}
                              max={1}
                              step={0.05}
                              disabled={activeCharObj.locked}
                              value={activeCharObj.mouthOpen ?? 0}
                              onPointerDown={beginSliderDrag}
                              onPointerUp={endSliderDrag}
                              onKeyUp={endSliderDrag}
                              onChange={(e) =>
                                updateActiveFaceLive({ mouthOpen: Number(e.target.value) })
                              }
                              className="w-full accent-sky-400 cursor-pointer"
                            />
                          </label>
                        </div>

                        {/* Group 4: Left Shoulder & Elbow */}
                        <div className="space-y-1.5 rounded border border-slate-800 bg-[#11151E] p-2">
                          <div className="font-semibold uppercase tracking-wider text-slate-400">
                            Left Arm (R15)
                          </div>
                          {(
                            [
                              ['leftShoulderPitch', 'Shoulder Pitch', -2.4, 1.2],
                              ['leftShoulderRoll', 'Shoulder Out', -0.2, 1.4],
                              ['leftElbowBend', 'Elbow Bend', 0, 2.3],
                            ] as const
                          ).map(([key, label, min, max]) => {
                            const val = activeCharObj.customBoneOffsets?.[key] ?? 0;
                            return (
                              <label key={key} className="flex flex-col gap-0.5">
                                <span className="flex justify-between text-slate-400">
                                  <span>{label}</span>
                                  <span className="font-mono text-slate-200 tabular-nums">
                                    {Math.round((val * 180) / Math.PI)}°
                                  </span>
                                </span>
                                <input
                                  type="range"
                                  aria-label={`Left ${label}`}
                                  min={min}
                                  max={max}
                                  step={0.05}
                                  disabled={activeCharObj.locked}
                                  value={val}
                                  onPointerDown={beginSliderDrag}
                                  onPointerUp={endSliderDrag}
                                  onKeyUp={endSliderDrag}
                                  onChange={(e) => updateActiveBoneLive(key, Number(e.target.value))}
                                  className="w-full accent-amber-500 cursor-pointer"
                                />
                              </label>
                            );
                          })}
                        </div>

                        {/* Group 5: Right Shoulder & Elbow */}
                        <div className="space-y-1.5 rounded border border-slate-800 bg-[#11151E] p-2">
                          <div className="font-semibold uppercase tracking-wider text-slate-400">
                            Right Arm (R15)
                          </div>
                          {(
                            [
                              ['rightShoulderPitch', 'Shoulder Pitch', -2.4, 1.2],
                              ['rightShoulderRoll', 'Shoulder Out', -1.4, 0.2],
                              ['rightElbowBend', 'Elbow Bend', 0, 2.3],
                            ] as const
                          ).map(([key, label, min, max]) => {
                            const val = activeCharObj.customBoneOffsets?.[key] ?? 0;
                            return (
                              <label key={key} className="flex flex-col gap-0.5">
                                <span className="flex justify-between text-slate-400">
                                  <span>{label}</span>
                                  <span className="font-mono text-slate-200 tabular-nums">
                                    {Math.round((val * 180) / Math.PI)}°
                                  </span>
                                </span>
                                <input
                                  type="range"
                                  aria-label={`Right ${label}`}
                                  min={min}
                                  max={max}
                                  step={0.05}
                                  disabled={activeCharObj.locked}
                                  value={val}
                                  onPointerDown={beginSliderDrag}
                                  onPointerUp={endSliderDrag}
                                  onKeyUp={endSliderDrag}
                                  onChange={(e) => updateActiveBoneLive(key, Number(e.target.value))}
                                  className="w-full accent-amber-500 cursor-pointer"
                                />
                              </label>
                            );
                          })}
                        </div>

                        {/* Group 6: Left & Right Hips / Knees */}
                        <div className="space-y-1.5 rounded border border-slate-800 bg-[#11151E] p-2">
                          <div className="font-semibold uppercase tracking-wider text-slate-400">
                            Hips &amp; Knees (R15)
                          </div>
                          {(
                            [
                              ['leftHipPitch', 'L Hip Pitch', -1.4, 1.2],
                              ['leftKneeBend', 'L Knee Bend', 0, 2.2],
                              ['rightHipPitch', 'R Hip Pitch', -1.4, 1.2],
                              ['rightKneeBend', 'R Knee Bend', 0, 2.2],
                            ] as const
                          ).map(([key, label, min, max]) => {
                            const val = activeCharObj.customBoneOffsets?.[key] ?? 0;
                            return (
                              <label key={key} className="flex flex-col gap-0.5">
                                <span className="flex justify-between text-slate-400">
                                  <span>{label}</span>
                                  <span className="font-mono text-slate-200 tabular-nums">
                                    {Math.round((val * 180) / Math.PI)}°
                                  </span>
                                </span>
                                <input
                                  type="range"
                                  aria-label={label}
                                  min={min}
                                  max={max}
                                  step={0.05}
                                  disabled={activeCharObj.locked}
                                  value={val}
                                  onPointerDown={beginSliderDrag}
                                  onPointerUp={endSliderDrag}
                                  onKeyUp={endSliderDrag}
                                  onChange={(e) => updateActiveBoneLive(key, Number(e.target.value))}
                                  className="w-full accent-amber-500 cursor-pointer"
                                />
                              </label>
                            );
                          })}
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {dockTab === 'vfx' && (
                <div className="flex flex-wrap items-center gap-1.5">
                  {VFX_OPTIONS.map((fx) => (
                    <button
                      key={fx.id}
                      type="button"
                      onClick={() => onUpdateStage({ vfx: fx.id })}
                      className={`rounded-md border px-2.5 py-1.5 text-xs font-medium cursor-pointer whitespace-nowrap ${
                        stageState.vfx === fx.id
                          ? 'border-amber-400 bg-amber-500/15 text-amber-200'
                          : 'border-slate-800 bg-slate-900/80 text-slate-300 hover:border-slate-600'
                      }`}
                    >
                      {fx.label}
                    </button>
                  ))}
                </div>
              )}

              {dockTab === 'camera' && (
                <div className="space-y-3">
                  <div className="grid grid-cols-1 items-center gap-3 md:grid-cols-3">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {(Object.keys(CAMERA_PRESETS) as StageState['cameraPreset'][]).map((cid) => (
                        <button
                          key={cid}
                          type="button"
                          onClick={() =>
                            onUpdateStage({ cameraPreset: cid }, { recordHistory: false })
                          }
                          className={`rounded-md border px-2.5 py-1 text-xs font-medium cursor-pointer whitespace-nowrap ${
                            stageState.cameraPreset === cid
                              ? 'border-amber-400 bg-amber-500/15 text-amber-200'
                              : 'border-slate-800 bg-slate-900/80 text-slate-300 hover:border-slate-600'
                          }`}
                        >
                          {CAMERA_PRESETS[cid].label}
                        </button>
                      ))}
                      <button
                        type="button"
                        onClick={() => {
                          cameraGoalRef.current.pos.set(...CAMERA_PRESETS.hero.pos);
                          cameraGoalRef.current.target.set(...CAMERA_PRESETS.hero.target);
                          cameraGoalRef.current.active = true;
                          onUpdateStage(
                            { cameraPreset: 'hero', fov: 42, explodedView: 0 },
                            { recordHistory: false }
                          );
                        }}
                        title="Reset camera"
                        className="inline-flex items-center gap-1 rounded-md border border-slate-700 px-2 py-1 text-xs text-slate-300 hover:text-white cursor-pointer"
                      >
                        <RotateCcw className="h-3 w-3" />
                        Reset
                      </button>
                    </div>

                    <div>
                      <label className="mb-1 flex items-center justify-between text-[11px] font-medium text-slate-300">
                        <span>Cinematic FOV</span>
                        <span className="font-mono text-slate-200 tabular-nums">
                          {stageState.fov}°
                        </span>
                      </label>
                      <input
                        type="range"
                        aria-label="Cinematic camera field of view"
                        title="Adjust camera lens field of view (24° telephoto to 75° wide angle)"
                        min={24}
                        max={75}
                        step={1}
                        value={stageState.fov}
                        onChange={(e) => onUpdateStage({ fov: Number(e.target.value) })}
                        className="w-full accent-amber-500 cursor-pointer"
                      />
                    </div>

                    <div>
                      <label className="mb-1 flex items-center justify-between text-[11px] font-medium text-slate-300">
                        <span>Rig Exploded View</span>
                        <span className="font-mono text-slate-200 tabular-nums">
                          {Math.round(stageState.explodedView * 100)}%
                        </span>
                      </label>
                      <input
                        type="range"
                        aria-label="Rig exploded view separation"
                        title="Separate R15 character limbs to inspect articulation joints"
                        min={0}
                        max={1}
                        step={0.05}
                        value={stageState.explodedView}
                        onChange={(e) =>
                          onUpdateStage(
                            { explodedView: Number(e.target.value) },
                            { recordHistory: false }
                          )
                        }
                        className="w-full accent-sky-400 cursor-pointer"
                      />
                    </div>
                  </div>

                  {/* Aspect Framing Lock, Safe-Zone Toggles & Direct Video Export Bar */}
                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 pt-2.5">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {(Object.keys(ASPECT_RATIO_PRESETS) as AspectRatioPreset[]).map((ap) => (
                        <button
                          key={ap}
                          type="button"
                          onClick={() => setAspectPreset(ap)}
                          className={`rounded-md border px-2 py-1 text-[11px] font-medium cursor-pointer whitespace-nowrap ${
                            aspectPreset === ap
                              ? 'border-amber-400 bg-amber-500/15 text-amber-200'
                              : 'border-slate-800 bg-slate-900/80 text-slate-300 hover:border-slate-600'
                          }`}
                        >
                          {ASPECT_RATIO_PRESETS[ap].shortLabel}
                        </button>
                      ))}
                      <button
                        type="button"
                        onClick={() => setShowThirdsGrid((p) => !p)}
                        className={`rounded-md border px-2 py-1 text-[11px] font-medium cursor-pointer ${
                          showThirdsGrid
                            ? 'border-sky-400/50 bg-sky-500/15 text-sky-200'
                            : 'border-slate-800 bg-slate-900/80 text-slate-400 hover:text-white'
                        }`}
                      >
                        Thirds Grid
                      </button>
                      <button
                        type="button"
                        onClick={() => setShowSafeZones((p) => !p)}
                        className={`rounded-md border px-2 py-1 text-[11px] font-medium cursor-pointer ${
                          showSafeZones
                            ? 'border-emerald-400/50 bg-emerald-500/15 text-emerald-200'
                            : 'border-slate-800 bg-slate-900/80 text-slate-400 hover:text-white'
                        }`}
                      >
                        Shorts Safe-Zones (G)
                      </button>
                      <label className="inline-flex items-center gap-1.5 pl-1 text-[11px] text-slate-300 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={burnInCaptions}
                          onChange={(e) => setBurnInCaptions(e.target.checked)}
                          className="accent-amber-500"
                        />
                        <span>Burn-In Captions</span>
                      </label>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => exportShotRef.current?.()}
                        className="inline-flex items-center gap-1.5 rounded-md border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:border-slate-500 cursor-pointer whitespace-nowrap"
                      >
                        <Camera className="h-3.5 w-3.5" />
                        PNG Frame
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setTimelinePlaying(false);
                          setVideoExportOpen(true);
                        }}
                        className="inline-flex items-center gap-1.5 rounded-md bg-amber-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-amber-400 cursor-pointer whitespace-nowrap"
                      >
                        <Film className="h-3.5 w-3.5" />
                        Export Video (.WebM / PNG ZIP)
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
        </div>

        {/* Collapsible Multi-Track Cinema Timeline & Shot Sequencer */}
        <CinemaTimeline
          timeline={timeline}
          isPlaying={timelinePlaying}
          isExpanded={timelineExpanded}
          stageState={stageState}
          loadedAudioTracks={loadedAudioTracks}
          isGeneratingVoiceover={isGeneratingVoiceover}
          onUploadAudioTrack={handleUploadAudioTrack}
          onClearAudioTrack={handleClearAudioTrack}
          onGenerateAiVoiceover={handleGenerateAiVoiceover}
          onSynthesizeAudioPreset={handleSynthesizeAudioPreset}
          onToggleExpanded={handleToggleTimelineExpanded}
          onTogglePlay={handleToggleTimelinePlay}
          onScrubTime={handleScrubTimeline}
          onUpdateTimeline={onUpdateTimeline}
          onCaptureViewportCamera={() => getViewportCameraRef.current?.() ?? null}
          onNotify={onNotify}
        />
      </div>

      {/* Live Blender 3D Repository Browser Modal */}
      {blenderLibraryOpen && (
        <BlenderLibraryBrowser
          variant="modal"
          onSpawnAsset={handleSpawnBlenderAsset}
          onClose={() => setBlenderLibraryOpen(false)}
          onNotify={onNotify}
          spawnButtonLabel="Spawn"
        />
      )}

      {/* Direct Video Export Modal (Real-Time WebM + Deterministic Frame-by-Frame HQ + SRT/VTT + Shorts Metadata) */}
      {videoExportOpen && (
        <VideoExportModal
          timeline={timeline}
          loadedAudioTracks={loadedAudioTracks}
          aspectPreset={aspectPreset}
          dioramaId={stageState.dioramaId}
          episodeTitle={episodeTitle}
          channelHandle={channelHandle}
          burnInCaptions={burnInCaptions}
          onChangeBurnInCaptions={setBurnInCaptions}
          onOpenThumbnailMaker={
            onOpenThumbnailMaker
              ? () => {
                  setVideoExportOpen(false);
                  onOpenThumbnailMaker();
                }
              : undefined
          }
          onBeginExportSession={(w, h) => beginExportSessionRef.current?.(w, h) ?? false}
          onRenderFrameAtTime={(req) => renderExportFrameRef.current?.(req)}
          onEndExportSession={() => endExportSessionRef.current?.()}
          onClose={() => setVideoExportOpen(false)}
          onNotify={onNotify}
        />
      )}
    </section>
  );
};
