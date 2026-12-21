import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Box,
  CheckCircle2,
  Clapperboard,
  Command,
  Download,
  Film,
  FolderKanban,
  FolderOpen,
  HardDrive,
  HelpCircle,
  Save,
  Sparkles,
} from 'lucide-react';
import type { User } from 'firebase/auth';
import type {
  BlenderLibraryAsset,
  ChannelFolderProfile,
  CustomPosePreset,
  EpisodeRecord,
  HandAttachSocket,
  ProceduralAssetBlueprint,
  RobloxCharacterAsset,
  SceneHistoryState,
  SceneObject,
  StageState,
  StoryScriptAsset,
  StudioWorkflowMode,
  TimelineProject,
} from './types/studio';
import {
  INITIAL_CHANNELS,
  INITIAL_CHARACTERS,
  INITIAL_PROPS,
  INITIAL_SCRIPTS,
  INITIAL_VFX_RECIPES,
  INITIAL_VOICE_EFFECTS,
} from './data/studioLibrary';
import { generateTimelineRobloxLuau } from './utils/exportExtrasLogic';
import { createProceduralSceneObject } from './utils/assetForgeLogic';
import {
  createEpisodeRecord,
  deleteEpisodeRecord,
  duplicateEpisodeRecord,
  loadEpisodesFromStorage,
  renameEpisodeRecord,
  saveEpisodesToStorage,
  upsertEpisodeRecord,
} from './utils/episodeLibrary';
import {
  addSceneObject,
  applyStagePatchToScene,
  commitSnapshotToHistory,
  createHistory,
  createInitialStageState,
  duplicateSceneObject,
  parseProjectFile,
  pushHistory,
  redoHistory,
  removeSceneObject,
  serializeProjectFile,
  undoHistory,
  updateSceneObject,
} from './utils/sceneEditorLogic';
import { createCloudGlbSceneObject } from './utils/blenderLibraryLogic';
import { normalizeTimelineProject } from './utils/timelineEngine';
import {
  buildFallbackAnimaticPlan,
  buildTimelineFromAnimaticPlan,
  VALID_DIORAMA_IDS,
  type ScriptToAnimaticPlan,
} from './utils/scriptToTimelineLogic';
import {
  clearCachedDriveAccessToken,
  getCachedDriveAccessToken,
  initDriveAuthListener,
  signInWithGoogleDrive,
  signOutGoogleDrive,
} from './utils/googleDriveAuth';
import { RobloxStage3D, type StageCommandBridge } from './components/RobloxStage3D';
import { ChannelFoldersView } from './components/ChannelFoldersView';
import { AssetVaultView } from './components/AssetVaultView';
import { AiLabView, type LabToolId } from './components/AiLabView';
import { DriveSyncView, GoogleSignInButton } from './components/DriveSyncView';
import {
  CommandPaletteModal,
  type ExecutableStudioCommand,
} from './components/CommandPaletteModal';
import { ShortcutsCheatSheetModal } from './components/ShortcutsCheatSheetModal';
import { StudioTooltip } from './components/StudioTooltip';
import { AssetForgeModal } from './components/AssetForgeModal';
import { EpisodeLibraryModal } from './components/EpisodeLibraryModal';
import { ThumbnailMakerModal } from './components/ThumbnailMakerModal';
import { WorkflowModeBar } from './components/WorkflowModeBar';
import {
  hasVisitedStudio,
  markStudioVisited,
} from './utils/studioErgonomics';

type StudioTab = 'stage' | 'channels' | 'vault' | 'lab' | 'drive';

const STORAGE_KEYS = {
  channels: 'bloxforge_channels_v2',
  characters: 'bloxforge_characters_v3',
  scripts: 'bloxforge_scripts_v2',
  stage: 'bloxforge_stage_scene_v4',
  customPoses: 'bloxforge_custom_poses_v1',
  timeline: 'bloxforge_timeline_v2',
  blueprints: 'bloxforge_blueprints_v1',
};

const STARTER_CUSTOM_POSES: CustomPosePreset[] = [
  {
    id: 'pose-starter-lantern-hold',
    name: 'Hold Lantern High',
    expression: 'determined',
    lookX: 0.2,
    lookY: 0.1,
    mouthOpen: 0,
    bones: {
      headPitch: -0.08,
      waistPitch: 0.1,
      rightShoulderPitch: -1.15,
      rightElbowBend: 1.05,
      leftShoulderPitch: 0.22,
      leftElbowBend: 0.45,
    },
  },
  {
    id: 'pose-starter-kneel-aim',
    name: 'Tactical Crouch',
    expression: 'determined',
    lookX: 0,
    lookY: -0.1,
    mouthOpen: 0,
    bones: {
      waistPitch: 0.28,
      rightShoulderPitch: -1.25,
      rightElbowBend: 1.35,
      leftShoulderPitch: -0.95,
      leftElbowBend: 1.1,
      leftHipPitch: -0.65,
      leftKneeBend: 1.05,
      rightHipPitch: 0.35,
      rightKneeBend: 0.85,
    },
  },
];

function loadStoredArray<T>(key: string, fallback: T[]): T[] {
  try {
    const raw = window.localStorage.getItem(key);
    if (!raw) return fallback;
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) && parsed.length > 0 ? parsed : fallback;
  } catch {
    return fallback;
  }
}

function loadStoredStage(characters: RobloxCharacterAsset[]): StageState {
  const fallback = createInitialStageState(characters);
  try {
    const raw = window.localStorage.getItem(STORAGE_KEYS.stage);
    if (!raw) return fallback;
    const parsed = JSON.parse(raw) as Partial<StageState>;
    if (!parsed || !Array.isArray(parsed.sceneObjects) || parsed.sceneObjects.length === 0) {
      return fallback;
    }
    return {
      ...fallback,
      ...parsed,
      sceneObjects: parsed.sceneObjects,
    };
  } catch {
    return fallback;
  }
}

export default function App() {
  const autostart =
    typeof window !== 'undefined' &&
    new URLSearchParams(window.location.search).get('autostart') === '1';

  const [enteredWorkspace, setEnteredWorkspace] = useState<boolean>(
    () =>
      autostart ||
      hasVisitedStudio(typeof window !== 'undefined' ? window.localStorage : null)
  );
  const [activeTab, setActiveTab] = useState<StudioTab>('stage');
  const [workflowMode, setWorkflowMode] = useState<StudioWorkflowMode>('auto_director');
  const [commandPaletteOpen, setCommandPaletteOpen] = useState<boolean>(false);
  const [shortcutsOpen, setShortcutsOpen] = useState<boolean>(false);
  const [assetForgeOpen, setAssetForgeOpen] = useState<boolean>(false);
  const [episodeModalOpen, setEpisodeModalOpen] = useState<boolean>(false);
  const [thumbnailModalOpen, setThumbnailModalOpen] = useState<boolean>(false);

  const stageBridgeRef = useRef<StageCommandBridge | null>(null);
  const pendingStageActionRef = useRef<((bridge: StageCommandBridge) => void) | null>(null);
  const autoStageInFlightRef = useRef<boolean>(false);
  const activeScriptDraftRef = useRef<{ text: string; title?: string } | null>(null);

  const enterStudioWorkspace = () => {
    markStudioVisited(typeof window !== 'undefined' ? window.localStorage : null);
    setEnteredWorkspace(true);
  };

  useEffect(() => {
    if (enteredWorkspace) {
      markStudioVisited(typeof window !== 'undefined' ? window.localStorage : null);
    }
  }, [enteredWorkspace]);

  // Run any queued stage action right after switching back to the 3D Stage tab
  useEffect(() => {
    if (activeTab === 'stage' && pendingStageActionRef.current) {
      const action = pendingStageActionRef.current;
      const timer = window.setTimeout(() => {
        if (stageBridgeRef.current) {
          pendingStageActionRef.current = null;
          action(stageBridgeRef.current);
        }
      }, 40);
      return () => window.clearTimeout(timer);
    }
  }, [activeTab]);

  // Global keyboard shortcuts: Ctrl+K / Cmd+K (Command Palette) and ? (Shortcuts Cheat Sheet)
  useEffect(() => {
    const onGlobalKeyDown = (e: KeyboardEvent) => {
      const mod = e.ctrlKey || e.metaKey;
      if (mod && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (!enteredWorkspace) {
          enterStudioWorkspace();
        }
        setShortcutsOpen(false);
        setCommandPaletteOpen((prev) => !prev);
        return;
      }

      const target = e.target as HTMLElement | null;
      const typing =
        target instanceof HTMLInputElement ||
        target instanceof HTMLTextAreaElement ||
        target instanceof HTMLSelectElement ||
        (target instanceof HTMLElement && target.isContentEditable);

      if (!mod && !e.altKey && (e.key === '?' || (e.key === '/' && e.shiftKey)) && !typing) {
        e.preventDefault();
        if (!enteredWorkspace) {
          enterStudioWorkspace();
        }
        setCommandPaletteOpen(false);
        setShortcutsOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', onGlobalKeyDown);
    return () => window.removeEventListener('keydown', onGlobalKeyDown);
  }, [enteredWorkspace]);

  // Firebase Auth + strictly in-memory Google Drive access token
  const [driveUser, setDriveUser] = useState<User | null>(null);
  const [driveAccessToken, setDriveAccessToken] = useState<string | null>(
    getCachedDriveAccessToken()
  );
  const [isCheckingAuth, setIsCheckingAuth] = useState<boolean>(true);
  const [authNotice, setAuthNotice] = useState<string | null>(null);

  // Persistent local studio library (never stores OAuth tokens)
  const [channels, setChannels] = useState<ChannelFolderProfile[]>(() =>
    loadStoredArray(STORAGE_KEYS.channels, INITIAL_CHANNELS)
  );
  const [characters, setCharacters] = useState<RobloxCharacterAsset[]>(() =>
    loadStoredArray(STORAGE_KEYS.characters, INITIAL_CHARACTERS)
  );
  const [scripts, setScripts] = useState<StoryScriptAsset[]>(() =>
    loadStoredArray(STORAGE_KEYS.scripts, INITIAL_SCRIPTS)
  );
  const [customPoses, setCustomPoses] = useState<CustomPosePreset[]>(() =>
    loadStoredArray(STORAGE_KEYS.customPoses, STARTER_CUSTOM_POSES)
  );

  const [selectedChannelId, setSelectedChannelId] = useState<string>(
    () => channels[0]?.id ?? INITIAL_CHANNELS[0].id
  );
  const [combinerBrief, setCombinerBrief] = useState<string>('');
  const [labInitialTool, setLabInitialTool] = useState<LabToolId>('media');
  const [toast, setToast] = useState<string | null>(null);

  const projectInputRef = useRef<HTMLInputElement | null>(null);

  // 30-step Undo/Redo History wrapping multi-object StageState
  const [sceneHistory, setSceneHistory] = useState<SceneHistoryState>(() =>
    createHistory(loadStoredStage(loadStoredArray(STORAGE_KEYS.characters, INITIAL_CHARACTERS)))
  );

  const [timeline, setTimeline] = useState<TimelineProject>(() => {
    const initialObjs = sceneHistory.present.sceneObjects;
    try {
      const raw = window.localStorage.getItem(STORAGE_KEYS.timeline);
      if (!raw) return normalizeTimelineProject(undefined, initialObjs);
      return normalizeTimelineProject(JSON.parse(raw) as Partial<TimelineProject>, initialObjs);
    } catch {
      return normalizeTimelineProject(undefined, initialObjs);
    }
  });

  const [savedBlueprints, setSavedBlueprints] = useState<ProceduralAssetBlueprint[]>(() =>
    loadStoredArray(STORAGE_KEYS.blueprints, [])
  );

  const stageState = sceneHistory.present;
  const canUndo = sceneHistory.past.length > 0;
  const canRedo = sceneHistory.future.length > 0;

  const [episodes, setEpisodes] = useState<EpisodeRecord[]>(() => {
    const initialEp = createEpisodeRecord({
      id: 'ep-default-1',
      title: 'Episode 1: Main Cut',
      selectedChannelId,
      stageState,
      timeline,
    });
    return loadEpisodesFromStorage(initialEp);
  });
  const [activeEpisodeId, setActiveEpisodeId] = useState<string>(
    () => episodes[0]?.id ?? 'ep-default-1'
  );
  const activeEpisode =
    episodes.find((ep) => ep.id === activeEpisodeId) ?? episodes[0];

  useEffect(() => {
    const unsub = initDriveAuthListener((user) => {
      setDriveUser(user);
      if (!user) {
        setDriveAccessToken(null);
      }
      setIsCheckingAuth(false);
    });
    return unsub;
  }, []);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEYS.channels, JSON.stringify(channels));
    } catch {
      // Ignore storage quota issues
    }
  }, [channels]);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEYS.characters, JSON.stringify(characters));
    } catch {
      // Ignore storage quota issues
    }
  }, [characters]);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEYS.scripts, JSON.stringify(scripts));
    } catch {
      // Ignore storage quota issues
    }
  }, [scripts]);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEYS.stage, JSON.stringify(stageState));
    } catch {
      // Ignore storage quota issues
    }
  }, [stageState]);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEYS.customPoses, JSON.stringify(customPoses));
    } catch {
      // Ignore storage quota issues
    }
  }, [customPoses]);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEYS.timeline, JSON.stringify(timeline));
    } catch {
      // Ignore storage quota issues
    }
  }, [timeline]);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEYS.blueprints, JSON.stringify(savedBlueprints));
    } catch {
      // Ignore storage quota issues
    }
  }, [savedBlueprints]);

  // Keep active episode record synchronized with current stageState, timeline & channel
  useEffect(() => {
    setEpisodes((prev) => {
      const current = prev.find((e) => e.id === activeEpisodeId);
      if (!current) return prev;
      const updated = upsertEpisodeRecord(prev, {
        ...current,
        selectedChannelId,
        stageState,
        timeline,
      });
      saveEpisodesToStorage(updated);
      return updated;
    });
  }, [activeEpisodeId, selectedChannelId, stageState, timeline]);

  const showToast = (msg: string) => {
    setToast(msg);
    window.setTimeout(() => {
      setToast((prev) => (prev === msg ? null : prev));
    }, 3600);
  };

  const commitStageUpdate = (
    updater: (prev: StageState) => StageState,
    recordHistory = true
  ) => {
    setSceneHistory((prev) => {
      const next = updater(prev.present);
      if (next === prev.present) return prev;
      return recordHistory
        ? pushHistory(prev, next)
        : { ...prev, present: next };
    });
  };

  const handleUpdateStage = (
    patch: Partial<StageState>,
    options?: { recordHistory?: boolean }
  ) => {
    const record = options?.recordHistory ?? true;
    commitStageUpdate(
      (prev) => applyStagePatchToScene(prev, patch, characters),
      record
    );
  };

  const handleAddSceneObject = (obj: SceneObject) => {
    commitStageUpdate((prev) => addSceneObject(prev, obj), true);
  };

  const handleSpawnBlenderAssetFromVault = (asset: BlenderLibraryAsset) => {
    commitStageUpdate((prev) => {
      const newObj = createCloudGlbSceneObject(asset, prev.sceneObjects);
      return addSceneObject(prev, newObj);
    }, true);
    setActiveTab('stage');
    showToast(`Spawned "${asset.name}" in 3D Stage.`);
  };

  const handleUpdateSceneObject = (
    id: string,
    patch: Partial<SceneObject>,
    options?: { recordHistory?: boolean; replaceBones?: boolean }
  ) => {
    commitStageUpdate(
      (prev) => updateSceneObject(prev, id, patch, { replaceBones: options?.replaceBones }),
      options?.recordHistory ?? true
    );
  };

  const handleCommitHistorySnapshot = (preDragSnapshot: StageState) => {
    setSceneHistory((prev) => commitSnapshotToHistory(prev, preDragSnapshot));
  };

  const handleSaveCustomPose = (preset: CustomPosePreset) => {
    setCustomPoses((prev) => [preset, ...prev.filter((p) => p.name !== preset.name)]);
    showToast(`Saved custom pose "${preset.name}".`);
  };

  const handleDeleteCustomPose = (poseId: string) => {
    setCustomPoses((prev) => prev.filter((p) => p.id !== poseId));
  };

  const handleDuplicateSceneObject = (id: string) => {
    const newId = `obj-dup-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 5)}`;
    commitStageUpdate((prev) => duplicateSceneObject(prev, id, newId), true);
    showToast('Duplicated object on 3D Stage.');
  };

  const handleDeleteSceneObject = (id: string) => {
    const target = stageState.sceneObjects.find((o) => o.id === id);
    if (!target) return;
    if (target.locked) {
      showToast(`Unlock "${target.name}" in Explorer before deleting.`);
      return;
    }
    commitStageUpdate((prev) => removeSceneObject(prev, id), true);
    showToast(`Removed "${target.name}" from scene.`);
  };

  const handleUndo = () => {
    if (!canUndo) return;
    setSceneHistory((prev) => undoHistory(prev));
    showToast('Undid last scene edit.');
  };

  const handleRedo = () => {
    if (!canRedo) return;
    setSceneHistory((prev) => redoHistory(prev));
    showToast('Redid scene edit.');
  };

  const handleSaveProject = () => {
    const json = serializeProjectFile(stageState, selectedChannelId, timeline);
    const blob = new Blob([json], { type: 'application/json;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `bloxforge-project-${new Date().toISOString().slice(0, 10)}.bloxforge.json`;
    a.click();
    URL.revokeObjectURL(url);
    showToast(`Saved project (${stageState.sceneObjects.length} objects + timeline) as .bloxforge.json.`);
  };

  const handleLoadProjectFile = async (file: File) => {
    try {
      const text = await file.text();
      const parsed = parseProjectFile(text);
      if (!parsed.ok) {
        showToast(`Load failed: ${parsed.error}`);
        return;
      }
      setSceneHistory((prev) => pushHistory(prev, parsed.project.stageState));
      if (parsed.project.timeline) {
        setTimeline(
          normalizeTimelineProject(
            parsed.project.timeline,
            parsed.project.stageState.sceneObjects
          )
        );
      }
      if (parsed.project.selectedChannelId) {
        setSelectedChannelId(parsed.project.selectedChannelId);
      }
      setActiveTab('stage');
      showToast(
        `Loaded "${file.name}" (${parsed.project.stageState.sceneObjects.length} scene objects).`
      );
    } catch {
      showToast('Unable to read the selected project file.');
    }
  };

  const handleGoogleSignIn = async () => {
    setAuthNotice(null);
    try {
      const { user, accessToken } = await signInWithGoogleDrive();
      setDriveUser(user);
      setDriveAccessToken(accessToken);
      enterStudioWorkspace();
      showToast(`Connected Google Drive as ${user.email || user.displayName || 'Google user'}`);
    } catch (err) {
      setAuthNotice(
        err instanceof Error ? err.message : 'Unable to connect Google Drive.'
      );
    }
  };

  const handleGoogleSignOut = async () => {
    await signOutGoogleDrive();
    setDriveUser(null);
    setDriveAccessToken(null);
    showToast('Signed out of Google Drive.');
  };

  const handleDriveSessionExpired = (message: string) => {
    clearCachedDriveAccessToken();
    setDriveAccessToken(null);
    setAuthNotice(message);
  };

  const activeChannel =
    channels.find((c) => c.id === selectedChannelId) ?? channels[0];

  const handleExportActiveLua = () => {
    if (!activeChannel) return;
    const selectedCharObj =
      stageState.sceneObjects.find(
        (o) => o.id === stageState.selectedObjectId && o.kind === 'character'
      ) ?? stageState.sceneObjects.find((o) => o.kind === 'character');
    const activeChar = characters.find(
      (c) => c.id === (selectedCharObj?.assetId ?? stageState.characterId)
    );
    const activeVfx = INITIAL_VFX_RECIPES.find((v) => v.vfxType === stageState.vfx);
    const luau = generateTimelineRobloxLuau(
      activeChannel,
      timeline,
      stageState,
      activeChar,
      activeVfx
    );
    const blob = new Blob([luau], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${activeChannel.folderName.toLowerCase().replace(/[^a-z0-9]+/g, '_')}_timeline_rig.lua`;
    a.click();
    URL.revokeObjectURL(url);
    showToast(
      `Exported full Timeline & Future Lighting Luau script (${timeline.shots.length} shots).`
    );
  };

  const handleSelectEpisode = (episodeId: string) => {
    const target = episodes.find((e) => e.id === episodeId);
    if (!target) return;
    setActiveEpisodeId(target.id);
    setSceneHistory(createHistory(structuredClone(target.stageState)));
    setTimeline(
      normalizeTimelineProject(
        structuredClone(target.timeline),
        target.stageState.sceneObjects
      )
    );
    setSelectedChannelId(target.selectedChannelId);
    setEpisodeModalOpen(false);
    setActiveTab('stage');
    showToast(`Switched to episode "${target.title}".`);
  };

  const handleCreateEpisode = (title: string) => {
    const freshStage = createInitialStageState(characters);
    const freshTimeline = normalizeTimelineProject(undefined, freshStage.sceneObjects);
    const created = createEpisodeRecord({
      title,
      selectedChannelId,
      stageState: freshStage,
      timeline: freshTimeline,
    });
    setEpisodes((prev) => {
      const next = [created, ...prev].slice(0, 24);
      saveEpisodesToStorage(next);
      return next;
    });
    setActiveEpisodeId(created.id);
    setSceneHistory(createHistory(freshStage));
    setTimeline(freshTimeline);
    setActiveTab('stage');
    showToast(`Created new episode "${created.title}".`);
  };

  const handleDuplicateEpisode = (episodeId: string) => {
    setEpisodes((prev) => {
      const { episodes: next, created } = duplicateEpisodeRecord(prev, episodeId);
      if (created) {
        saveEpisodesToStorage(next);
        setActiveEpisodeId(created.id);
        setSceneHistory(createHistory(structuredClone(created.stageState)));
        setTimeline(
          normalizeTimelineProject(
            structuredClone(created.timeline),
            created.stageState.sceneObjects
          )
        );
        showToast(`Duplicated episode as "${created.title}".`);
      }
      return next;
    });
  };

  const handleRenameEpisode = (episodeId: string, nextTitle: string) => {
    setEpisodes((prev) => {
      const next = renameEpisodeRecord(prev, episodeId, nextTitle);
      saveEpisodesToStorage(next);
      return next;
    });
    showToast(`Renamed episode to "${nextTitle.trim()}".`);
  };

  const handleDeleteEpisode = (episodeId: string) => {
    setEpisodes((prev) => {
      if (prev.length <= 1) return prev;
      const next = deleteEpisodeRecord(prev, episodeId);
      saveEpisodesToStorage(next);
      if (episodeId === activeEpisodeId && next[0]) {
        setActiveEpisodeId(next[0].id);
        setSceneHistory(createHistory(structuredClone(next[0].stageState)));
        setTimeline(
          normalizeTimelineProject(
            structuredClone(next[0].timeline),
            next[0].stageState.sceneObjects
          )
        );
      }
      return next;
    });
    showToast('Deleted episode from library.');
  };

  const handleSaveBlueprint = (bp: ProceduralAssetBlueprint) => {
    setSavedBlueprints((prev) => [bp, ...prev.filter((item) => item.id !== bp.id)].slice(0, 32));
  };

  const handleSpawnProceduralAsset = (
    bp: ProceduralAssetBlueprint,
    attach?: { targetObjectId: string; hand: HandAttachSocket }
  ) => {
    const newObj = createProceduralSceneObject(bp, stageState.sceneObjects, attach);
    handleAddSceneObject(newObj);
    setAssetForgeOpen(false);
    setActiveTab('stage');
    showToast(
      attach
        ? `Spawned "${bp.name}" into character's ${attach.hand} hand.`
        : `Spawned forged 3D asset "${bp.name}" on stage.`
    );
  };

  const handleSpawnInternetUrlAsset = (
    url: string,
    name: string,
    attach?: { targetObjectId: string; hand: HandAttachSocket }
  ) => {
    const cleanName = name.trim() || 'Internet 3D Model';
    const existingCount = stageState.sceneObjects.filter(
      (o) => o.kind === 'glb' || o.kind === 'procedural'
    ).length;
    const newObj: SceneObject = {
      id: `obj-url-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 5)}`,
      kind: 'glb',
      name: cleanName,
      assetId: `url-${Date.now().toString(36)}`,
      remoteAssetUrl: url,
      position: attach ? [0, 0, 0] : [((existingCount % 4) - 1.5) * 1.4, 0, 1.3],
      rotation: [0, 0, 0],
      scale: [1, 1, 1],
      visible: true,
      locked: false,
      attachedToObjectId: attach?.targetObjectId ?? null,
      attachedHand: attach?.hand ?? null,
    };
    handleAddSceneObject(newObj);
    setAssetForgeOpen(false);
    setActiveTab('stage');
    showToast(
      attach
        ? `Imported "${cleanName}" from URL into character's ${attach.hand} hand.`
        : `Imported "${cleanName}" from public URL onto 3D Stage.`
    );
  };

  const handleAddChannel = (channel: ChannelFolderProfile) => {
    setChannels((prev) => [channel, ...prev]);
    setSelectedChannelId(channel.id);
    showToast(`Created separate channel folder "${channel.folderName}".`);
  };

  const handleAddCharacter = (char: RobloxCharacterAsset) => {
    setCharacters((prev) => [char, ...prev]);
    showToast(`Added 3D character "${char.name}" to Asset Vault.`);
  };

  const handleUpdateCharacter = (updated: RobloxCharacterAsset) => {
    setCharacters((prev) => prev.map((c) => (c.id === updated.id ? updated : c)));
    showToast(`Updated "${updated.name}" appearance.`);
  };

  const handleUpdateScript = (updated: StoryScriptAsset) => {
    setScripts((prev) => prev.map((s) => (s.id === updated.id ? updated : s)));
    showToast(`Saved edits to "${updated.title}".`);
  };

  const handleAddScript = (created: StoryScriptAsset) => {
    setScripts((prev) => [created, ...prev]);
    showToast(`Added script "${created.title}" to reusable archive.`);
  };

  const runStageAction = (fn: (bridge: StageCommandBridge) => void) => {
    if (activeTab === 'stage' && stageBridgeRef.current) {
      fn(stageBridgeRef.current);
    } else {
      pendingStageActionRef.current = fn;
      setActiveTab('stage');
    }
  };

  const handleActiveScriptChange = useCallback((scriptText: string, title?: string) => {
    activeScriptDraftRef.current = { text: scriptText, title };
  }, []);

  const handleAutoStageScript = async (
    scriptText: string,
    title?: string
  ): Promise<boolean> => {
    const trimmed = scriptText.trim();
    if (!trimmed) {
      showToast('Paste or select a story script first to Auto-Stage in 3D.');
      return false;
    }
    if (autoStageInFlightRef.current) {
      return false;
    }
    autoStageInFlightRef.current = true;
    activeScriptDraftRef.current = { text: trimmed, title };

    const characterInputs = characters.map((c) => ({
      id: c.id,
      name: c.name,
      role: c.role,
      accentHex: c.accentHex,
    }));

    try {
      let plan: ScriptToAnimaticPlan | null = null;
      try {
        const res = await fetch('/api/ai/script-to-timeline', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            scriptText: trimmed,
            title: title?.trim() || undefined,
            characters: characterInputs,
            dioramas: [...VALID_DIORAMA_IDS],
          }),
        });
        const data = (await res.json()) as { plan?: ScriptToAnimaticPlan; error?: string };
        if (res.ok && data?.plan && Array.isArray(data.plan.shots) && data.plan.shots.length > 0) {
          plan = data.plan;
        }
      } catch {
        // Network failure falls back cleanly to deterministic local parser
      }

      if (!plan) {
        plan = buildFallbackAnimaticPlan(trimmed, characterInputs, {
          title: title?.trim() || undefined,
          dioramas: [...VALID_DIORAMA_IDS],
        });
      }

      const { timeline: nextTimeline, dioramaId } = buildTimelineFromAnimaticPlan(
        plan,
        stageState.sceneObjects,
        characterInputs
      );

      setTimeline({
        ...nextTimeline,
        timelineMode: true,
        currentTimeSec: 0,
      });

      const initialLightingPreset =
        nextTimeline.lightingKeyframes[0]?.lightingPreset ?? stageState.lightingPreset;

      handleUpdateStage({
        dioramaId,
        lightingPreset: initialLightingPreset,
      });

      runStageAction((bridge) => {
        bridge.startAnimaticPlayback({
          aspectPreset: '9:16',
          expandTimeline: true,
        });
      });

      const shotCount = nextTimeline.shots.length;
      const titleSuffix = title?.trim() ? ` for "${title.trim()}"` : '';
      showToast(
        `Auto-staged ${shotCount} cinematic ${shotCount === 1 ? 'shot' : 'shots'}${titleSuffix} in 9:16 Shorts mode.`
      );
      return true;
    } finally {
      autoStageInFlightRef.current = false;
    }
  };

  const studioCommands: ExecutableStudioCommand[] = useMemo(
    () => [
      {
        id: 'auto-stage-current-script',
        title: 'Auto-Stage Current Script in 3D',
        subtitle: 'Convert active Combiner or saved script into a playing 9:16 3D animatic',
        category: 'Timeline & Export',
        keywords: ['auto', 'stage', 'script', 'animatic', '3d', 'timeline', 'shorts', 'direct'],
        run: () => {
          const draft = activeScriptDraftRef.current;
          const fallbackScript = scripts[0];
          const textToStage =
            draft?.text?.trim() ||
            combinerBrief.trim() ||
            fallbackScript?.scriptText ||
            '';
          const titleToStage =
            draft?.title ||
            (combinerBrief.trim() ? 'Combiner Script Brief' : fallbackScript?.title);
          void handleAutoStageScript(textToStage, titleToStage);
        },
      },
      {
        id: 'aspect-9-16',
        title: 'Switch to 9:16 Shorts',
        subtitle: 'Lock vertical 1080×1920 Shorts framing mask',
        category: 'Viewport & Framing',
        keywords: ['9:16', 'vertical', 'shorts', 'tiktok', 'reels', 'aspect'],
        run: () => runStageAction((b) => b.setAspectPreset('9:16')),
      },
      {
        id: 'aspect-16-9',
        title: 'Switch to 16:9 Cinema',
        subtitle: 'Lock widescreen 1920×1080 cinema letterbox framing',
        category: 'Viewport & Framing',
        keywords: ['16:9', 'widescreen', 'cinema', 'youtube', 'aspect'],
        run: () => runStageAction((b) => b.setAspectPreset('16:9')),
      },
      {
        id: 'aspect-free',
        title: 'Reset to Free Viewport',
        subtitle: 'Remove aspect letterbox/pillarbox framing lock',
        category: 'Viewport & Framing',
        keywords: ['free', 'viewport', 'unlock', 'aspect'],
        run: () => runStageAction((b) => b.setAspectPreset('free')),
      },
      {
        id: 'toggle-safe-zones',
        title: 'Toggle Shorts Safe-Zones & Thirds Grid',
        subtitle: 'Show YouTube Shorts / TikTok UI overlay guides',
        category: 'Viewport & Framing',
        shortcut: 'G',
        keywords: ['safe', 'zones', 'grid', 'thirds', 'caption'],
        run: () => runStageAction((b) => b.toggleSafeZones()),
      },
      {
        id: 'add-character',
        title: 'Add Character to 3D Stage',
        subtitle: 'Spawn a Roblox R15 actor onto the stage',
        category: 'Scene & Assets',
        keywords: ['spawn', 'actor', 'character', 'roblox', 'cast'],
        run: () => runStageAction((b) => b.spawnFirstCharacter()),
      },
      {
        id: 'import-glb',
        title: 'Import Custom .GLB / .GLTF Model',
        subtitle: 'Load a local 3D model onto the stage',
        category: 'Scene & Assets',
        keywords: ['glb', 'gltf', 'import', 'upload', 'model', '3d'],
        run: () => runStageAction((b) => b.openImportGlb()),
      },
      {
        id: 'open-blender-library',
        title: 'Browse Blender 3D Asset Library',
        subtitle: 'Search & 1-click spawn 130+ cloud .glb models',
        category: 'Scene & Assets',
        keywords: ['blender', 'library', 'cloud', 'glb', 'props', 'vehicles'],
        run: () => runStageAction((b) => b.openBlenderLibrary()),
      },
      {
        id: 'lighting-storm',
        title: 'Apply Storm Betrayal Lighting',
        subtitle: '7800K cool storm rig with dramatic teal rim backlight',
        category: 'Lighting & Sets',
        keywords: ['storm', 'betrayal', 'rain', '7800k', 'lighting'],
        run: () => {
          handleUpdateStage({ lightingPreset: 'storm_betrayal' });
          setActiveTab('stage');
          showToast('Applied Storm Betrayal (7800K) lighting.');
        },
      },
      {
        id: 'lighting-golden',
        title: 'Apply Golden Hour Reveal Lighting',
        subtitle: '3800K warm cinematic sun for emotional beats',
        category: 'Lighting & Sets',
        keywords: ['golden', 'hour', 'warm', '3800k', 'sunset', 'lighting'],
        run: () => {
          handleUpdateStage({ lightingPreset: 'golden_hour' });
          setActiveTab('stage');
          showToast('Applied Golden Hour Reveal (3800K) lighting.');
        },
      },
      {
        id: 'lighting-crimson',
        title: 'Apply Crimson Climax Lighting',
        subtitle: '2200K intense fiery showdown lighting',
        category: 'Lighting & Sets',
        keywords: ['crimson', 'fire', 'boss', 'climax', '2200k', 'lighting'],
        run: () => {
          handleUpdateStage({ lightingPreset: 'crimson_climax' });
          setActiveTab('stage');
          showToast('Applied Crimson Climax (2200K) lighting.');
        },
      },
      {
        id: 'toggle-god-rays',
        title: 'Toggle Volumetric God-Rays',
        subtitle: 'Enable or disable feathered sun light shafts',
        category: 'Lighting & Sets',
        keywords: ['god', 'rays', 'volumetric', 'shafts', 'sun'],
        run: () => runStageAction((b) => b.toggleGodRays()),
      },
      {
        id: 'set-arctic-forest',
        title: 'Load Set: Arctic Pine Forest',
        subtitle: 'Snow-covered pines, falling snow & Finnish log cabin',
        category: 'Lighting & Sets',
        keywords: ['arctic', 'snow', 'pine', 'forest', 'cabin', 'diorama'],
        run: () => {
          handleUpdateStage({ dioramaId: 'arctic_pine_forest' });
          setActiveTab('stage');
          showToast('Loaded Arctic Pine Forest set.');
        },
      },
      {
        id: 'set-suburban-town',
        title: 'Load Set: Suburban Town Street',
        subtitle: 'Paved road, stylized houses, streetlamps & picket fences',
        category: 'Lighting & Sets',
        keywords: ['suburban', 'town', 'street', 'houses', 'diorama'],
        run: () => {
          handleUpdateStage({ dioramaId: 'suburban_town_street' });
          setActiveTab('stage');
          showToast('Loaded Suburban Town Street set.');
        },
      },
      {
        id: 'set-timber-interior',
        title: 'Load Set: Timber Interior Room',
        subtitle: 'Open-front wooden room with frosted window sunbeams',
        category: 'Lighting & Sets',
        keywords: ['timber', 'wooden', 'interior', 'room', 'indoors', 'diorama'],
        run: () => {
          handleUpdateStage({ dioramaId: 'wooden_interior_room' });
          setActiveTab('stage');
          showToast('Loaded Timber Interior Room set.');
        },
      },
      {
        id: 'insert-keyframe',
        title: 'Insert Camera Keyframe',
        subtitle: 'Capture current viewport camera & actor pose at playhead',
        category: 'Timeline & Export',
        shortcut: 'K',
        keywords: ['keyframe', 'camera', 'shot', 'timeline', 'record'],
        run: () => runStageAction((b) => b.insertCameraKeyframe()),
      },
      {
        id: 'toggle-timeline',
        title: 'Toggle Cinema Timeline',
        subtitle: 'Expand or collapse multi-track animation & audio lanes',
        category: 'Timeline & Export',
        shortcut: 'T',
        keywords: ['timeline', 'sequencer', 'tracks', 'audio', 'lip-sync'],
        run: () => runStageAction((b) => b.toggleTimeline()),
      },
      {
        id: 'export-video',
        title: 'Export Video (.WebM / PNG Sequence)',
        subtitle: 'Render real animated video or lossless PNG .ZIP',
        category: 'Timeline & Export',
        keywords: ['export', 'video', 'webm', 'png', 'zip', 'render'],
        run: () => runStageAction((b) => b.openVideoExport()),
      },
      {
        id: 'export-luau',
        title: 'Export Roblox Studio Luau Script',
        subtitle: 'Download Future lighting & full Timeline TweenService script',
        category: 'Timeline & Export',
        keywords: ['luau', 'lua', 'roblox', 'script', 'export'],
        run: () => handleExportActiveLua(),
      },
      {
        id: 'open-asset-forge',
        title: 'Open 3D Asset Forge · Copy URL · Video Extract',
        subtitle: 'Build parametric 3D props, import public .GLB URLs, or extract assets from video',
        category: 'Scene & Assets',
        keywords: ['forge', '3d', 'asset', 'url', 'glb', 'video', 'extract', 'prop', 'weapon'],
        run: () => setAssetForgeOpen(true),
      },
      {
        id: 'open-episode-library',
        title: 'Open Multi-Project Episode Library',
        subtitle: 'Create, duplicate, rename, or switch between saved episodes',
        category: 'Workspace & Views',
        keywords: ['episode', 'project', 'library', 'switch', 'series'],
        run: () => setEpisodeModalOpen(true),
      },
      {
        id: 'open-thumbnail-maker',
        title: 'Open 3D Viral Thumbnail Maker',
        subtitle: 'Snap 16:9 or 9:16 3D frames with bold hook typography and download .PNG',
        category: 'Timeline & Export',
        keywords: ['thumbnail', 'cover', 'poster', 'png', 'viral', 'shorts'],
        run: () => {
          setActiveTab('stage');
          setThumbnailModalOpen(true);
        },
      },
      {
        id: 'ai-voiceover-timeline',
        title: 'Generate Multi-Speaker AI Voiceover (Lip-Sync)',
        subtitle: 'Synthesize Gemini 3.8 TTS dialogue directly onto the Voiceover track',
        category: 'Timeline & Export',
        keywords: ['voiceover', 'tts', 'ai', 'voice', 'audio', 'lip-sync', 'speech'],
        run: () => runStageAction((b) => void b.generateAiVoiceover()),
      },
      {
        id: 'synth-quick-bgm',
        title: 'Synthesize Cinematic Dark Tension BGM',
        subtitle: 'Instant procedural WebAudio BGM track mounted to Timeline',
        category: 'Timeline & Export',
        keywords: ['bgm', 'music', 'synth', 'sfx', 'sound', 'audio'],
        run: () => runStageAction((b) => void b.synthesizeAudioPreset('tension_drone')),
      },
      {
        id: 'layout-director',
        title: 'Workspace: Director Mode',
        subtitle: 'Outliner + 3D Viewport + Multi-Track Timeline',
        category: 'Workspace & Views',
        keywords: ['director', 'layout', 'workspace', 'timeline', 'outliner'],
        run: () => runStageAction((b) => b.applyWorkspaceLayout('director')),
      },
      {
        id: 'layout-posing',
        title: 'Workspace: Posing Focus',
        subtitle: 'Full Viewport + R15 Bone & Face Pose Inspector',
        category: 'Workspace & Views',
        keywords: ['posing', 'bones', 'r15', 'layout', 'workspace'],
        run: () => runStageAction((b) => b.applyWorkspaceLayout('posing')),
      },
      {
        id: 'layout-zen',
        title: 'Workspace: Zen Preview (9:16)',
        subtitle: 'Clean fullscreen 9:16 vertical Shorts playback',
        category: 'Workspace & Views',
        keywords: ['zen', 'preview', 'fullscreen', '9:16', 'layout'],
        run: () => runStageAction((b) => b.applyWorkspaceLayout('zen')),
      },
      {
        id: 'open-ai-lab',
        title: 'Open AI Lab',
        subtitle: 'Story script combiner, video analyzer & Gemini tools',
        category: 'Workspace & Views',
        keywords: ['ai', 'lab', 'script', 'gemini', 'story'],
        run: () => setActiveTab('lab'),
      },
      {
        id: 'open-asset-vault',
        title: 'Open Asset Vault',
        subtitle: 'Characters, modular sets, scripts & Blender 3D models',
        category: 'Workspace & Views',
        keywords: ['vault', 'assets', 'characters', 'scripts'],
        run: () => setActiveTab('vault'),
      },
      {
        id: 'open-channels',
        title: 'Open Channel Folders',
        subtitle: 'Manage isolated viral channel styles & lighting rigs',
        category: 'Workspace & Views',
        keywords: ['channels', 'folders', 'viral', 'profiles'],
        run: () => setActiveTab('channels'),
      },
      {
        id: 'open-drive-sync',
        title: 'Open Google Drive Sync',
        subtitle: 'Sync centralized 3D assets & scripts to Drive',
        category: 'Workspace & Views',
        keywords: ['drive', 'google', 'sync', 'cloud', 'backup'],
        run: () => setActiveTab('drive'),
      },
      {
        id: 'open-shortcuts',
        title: 'Open Keyboard Shortcuts Cheat Sheet',
        subtitle: 'View all Viewport, Gizmo, Timeline & Camera shortcuts',
        category: 'Workspace & Views',
        shortcut: '?',
        keywords: ['shortcuts', 'keys', 'hotkeys', 'help', 'cheat'],
        run: () => setShortcutsOpen(true),
      },
    ],
    [activeTab, selectedChannelId, channels, characters, scripts, combinerBrief, stageState.sceneObjects, stageState.lightingPreset]
  );

  // Initial Google Drive Connect / Studio Entry Gate (bypassed automatically after first visit or via ?autostart=1)
  if (!enteredWorkspace && !(driveUser && driveAccessToken)) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#0B0D12] px-6 py-10 text-[#F3F4F6]">
        <div className="w-full max-w-2xl rounded-2xl border border-[#252B37] bg-[#141821] p-8 sm:p-10">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#F59E0B] text-[#0B0D12]">
              <Clapperboard className="h-4 w-4" />
            </div>
            <span className="text-base font-semibold tracking-tight text-[#F3F4F6]">
              BloxForge Studio
            </span>
          </div>

          <h1 className="mt-6 text-3xl font-semibold tracking-tight text-[#F3F4F6] sm:text-4xl">
            Cinematic Roblox 3D animation vault &amp; viral channel workbench
          </h1>
          <p className="mt-3 text-sm leading-relaxed text-[#9AA3B5]">
            Keep every viral channel&apos;s exact lighting shifts, voice DSP chains, facial
            expression triggers, hair physics, VFX recipes, and reusable scripts in separate folders
            — paired with a multi-actor Roblox Studio 3D Scene Editor and Luau export.
          </p>

          <div className="mt-6 grid grid-cols-1 gap-4 border-y border-[#252B37] py-5 sm:grid-cols-3">
            <div>
              <div className="text-xs font-semibold text-[#F3F4F6]">Isolated Channel Vaults</div>
              <p className="mt-1 text-xs text-[#9AA3B5]">
                Separate folders for each viral style with exact Kelvin, exposure, FOV, and VFX
                parameters.
              </p>
            </div>
            <div>
              <div className="text-xs font-semibold text-[#F3F4F6]">3D Roblox Scene Editor</div>
              <p className="mt-1 text-xs text-[#9AA3B5]">
                Multi-character staging, transform gizmos, modular props, .GLB import, and Luau
                export.
              </p>
            </div>
            <div>
              <div className="text-xs font-semibold text-[#F3F4F6]">Google Drive Sync</div>
              <p className="mt-1 text-xs text-[#9AA3B5]">
                Export centralized 3D asset folders and scripts directly to your Google Drive.
              </p>
            </div>
          </div>

          {authNotice && (
            <div className="mt-5 rounded-lg border border-amber-500/35 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
              {authNotice}
            </div>
          )}

          <div className="mt-7 flex flex-wrap items-center gap-4">
            <GoogleSignInButton
              onClick={() => void handleGoogleSignIn()}
              disabled={isCheckingAuth}
            />
            <button
              type="button"
              onClick={enterStudioWorkspace}
              className="rounded-lg border border-[#252B37] bg-[#1B212E] px-4 py-2.5 text-xs font-medium text-[#F3F4F6] hover:border-[#3A4356] focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none whitespace-nowrap shrink-0 cursor-pointer"
            >
              Open Local Studio
            </button>
          </div>
          <p className="mt-3 text-[11px] text-[#9CA3AF]">
            Connect Google Drive now for cloud asset exports, or open the local studio immediately
            and connect Drive anytime from the Drive Sync tab.
          </p>
        </div>
      </div>
    );
  }

  const navItems: Array<{ id: StudioTab; label: string; icon: React.ReactNode }> = [
    { id: 'stage', label: '3D Stage', icon: <Clapperboard className="h-3.5 w-3.5" /> },
    { id: 'channels', label: 'Channels', icon: <FolderKanban className="h-3.5 w-3.5" /> },
    { id: 'vault', label: 'Asset Vault', icon: <Box className="h-3.5 w-3.5" /> },
    { id: 'lab', label: 'AI Lab', icon: <Sparkles className="h-3.5 w-3.5" /> },
    { id: 'drive', label: 'Drive Sync', icon: <HardDrive className="h-3.5 w-3.5" /> },
  ];

  return (
    <div className="flex h-screen w-screen flex-col overflow-hidden bg-[#0B0D12] text-[#F3F4F6]">
      {/* Hidden Project JSON File Input */}
      <input
        ref={projectInputRef}
        type="file"
        accept=".json,.bloxforge.json"
        className="hidden"
        aria-label="Load BloxForge project JSON"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) {
            void handleLoadProjectFile(f);
            e.target.value = '';
          }
        }}
      />

      {/* Top Bar: strictly 1 row, 3 zones (Brand | Nav | Project & Export Actions) */}
      <header className="flex h-14 shrink-0 items-center justify-between gap-3 border-b border-[#252B37] bg-[#0E1117] px-4 sm:gap-6 sm:px-5">
        {/* Zone 1: Brand Wordmark */}
        <div className="flex items-center gap-2.5 whitespace-nowrap shrink-0">
          <div className="flex h-7 w-7 items-center justify-center rounded-md bg-[#F59E0B] text-[#0B0D12]">
            <Clapperboard className="h-4 w-4" />
          </div>
          <span className="text-sm font-semibold tracking-tight text-[#F3F4F6]">
            BloxForge Studio
          </span>
        </div>

        {/* Zone 2: Primary Navigation (Desktop) */}
        <nav
          aria-label="Studio sections"
          role="tablist"
          className="hidden md:flex items-center gap-1 overflow-x-auto no-scrollbar"
        >
          {navItems.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                role="tab"
                aria-selected={active}
                aria-label={item.label}
                onClick={() => setActiveTab(item.id)}
                className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors whitespace-nowrap shrink-0 focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none cursor-pointer ${
                  active
                    ? 'bg-[#1F2634] text-[#F59E0B]'
                    : 'text-[#9CA3AF] hover:bg-[#161B26] hover:text-[#F3F4F6]'
                }`}
              >
                {item.icon}
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Zone 3: Quick Command, Shortcuts, Save/Load Project (.json) + Primary Export Luau */}
        <div className="flex items-center gap-1.5 shrink-0">
          <StudioTooltip label="Quick Command Palette" shortcut="Ctrl+K">
            <button
              type="button"
              data-testid="open-command-palette-btn"
              aria-label="Open Quick Command Palette (Ctrl+K)"
              title="Quick Command Palette (Ctrl+K / Cmd+K)"
              onClick={() => {
                setShortcutsOpen(false);
                setCommandPaletteOpen(true);
              }}
              className="inline-flex items-center gap-1.5 rounded-md border border-[#252B37] bg-[#141821] px-2 py-1.5 text-xs font-medium text-[#D1D5DB] hover:border-amber-500/50 hover:text-white focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none whitespace-nowrap shrink-0 cursor-pointer"
            >
              <Command className="h-3.5 w-3.5 text-amber-400" />
              <span className="hidden xl:inline font-mono text-[10px] text-[#9CA3AF]">Ctrl+K</span>
            </button>
          </StudioTooltip>

          <StudioTooltip label="Keyboard Shortcuts" shortcut="?">
            <button
              type="button"
              data-testid="open-shortcuts-btn"
              aria-label="Open Keyboard Shortcuts Cheat Sheet (?)"
              title="Keyboard Shortcuts Cheat Sheet (?)"
              onClick={() => {
                setCommandPaletteOpen(false);
                setShortcutsOpen(true);
              }}
              className="inline-flex items-center justify-center rounded-md border border-[#252B37] bg-[#141821] p-1.5 text-xs font-medium text-[#D1D5DB] hover:border-amber-500/50 hover:text-white focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none shrink-0 cursor-pointer"
            >
              <HelpCircle className="h-3.5 w-3.5" />
            </button>
          </StudioTooltip>

          <StudioTooltip label="Multi-Project Episode Library">
            <button
              type="button"
              data-testid="open-episodes-btn"
              onClick={() => setEpisodeModalOpen(true)}
              aria-label="Open Multi-Project Episode Library"
              title="Switch, create, or duplicate episodes"
              className="inline-flex items-center gap-1.5 rounded-md border border-[#252B37] bg-[#141821] px-2.5 py-1.5 text-xs font-medium text-[#D1D5DB] hover:border-amber-500/50 hover:text-white focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none whitespace-nowrap shrink-0 cursor-pointer"
            >
              <Film className="h-3.5 w-3.5 text-amber-400" />
              <span className="hidden xl:inline max-w-[120px] truncate">
                {activeEpisode?.title ?? 'Episodes'}
              </span>
              <span className="rounded bg-[#1E2430] px-1 text-[10px] font-mono text-amber-300">
                {episodes.length}
              </span>
            </button>
          </StudioTooltip>

          <StudioTooltip label="Save project (.bloxforge.json)">
            <button
              type="button"
              onClick={handleSaveProject}
              aria-label="Save project file"
              title="Save .bloxforge.json project"
              className="inline-flex items-center gap-1.5 rounded-md border border-[#252B37] bg-[#141821] px-2.5 py-1.5 text-xs font-medium text-[#D1D5DB] hover:border-[#3A4356] hover:text-white focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none whitespace-nowrap shrink-0 cursor-pointer"
            >
              <Save className="h-3.5 w-3.5" />
              <span className="hidden lg:inline">Save</span>
            </button>
          </StudioTooltip>

          <StudioTooltip label="Load project (.bloxforge.json)">
            <button
              type="button"
              onClick={() => projectInputRef.current?.click()}
              aria-label="Load project file"
              title="Load .bloxforge.json project"
              className="inline-flex items-center gap-1.5 rounded-md border border-[#252B37] bg-[#141821] px-2.5 py-1.5 text-xs font-medium text-[#D1D5DB] hover:border-[#3A4356] hover:text-white focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none whitespace-nowrap shrink-0 cursor-pointer"
            >
              <FolderOpen className="h-3.5 w-3.5" />
              <span className="hidden lg:inline">Load</span>
            </button>
          </StudioTooltip>

          <button
            type="button"
            onClick={handleExportActiveLua}
            aria-label="Export Roblox Studio Luau script"
            title="Export Roblox Studio Future Lighting & Timeline TweenService Luau script"
            className="inline-flex items-center gap-1.5 rounded-md bg-[#F59E0B] px-3 py-1.5 text-xs font-semibold text-[#0B0D12] hover:bg-[#FBBF24] focus-visible:ring-2 focus-visible:ring-amber-300 focus-visible:outline-none whitespace-nowrap shrink-0 cursor-pointer"
          >
            <Download className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Export Luau</span>
            <span className="sm:hidden">Luau</span>
          </button>
        </div>
      </header>

      {/* Mobile & Compact Tablet Navigation Strip (<768px) */}
      <nav
        aria-label="Mobile studio sections"
        role="tablist"
        className="flex md:hidden shrink-0 items-center justify-between gap-1 border-b border-[#252B37] bg-[#0E1117] px-2 py-1.5"
      >
        {navItems.map((item) => {
          const active = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={active}
              aria-label={item.label}
              onClick={() => setActiveTab(item.id)}
              className={`inline-flex flex-1 flex-col items-center justify-center gap-0.5 rounded-md px-1.5 py-1 text-[10px] font-medium transition-colors whitespace-nowrap focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none cursor-pointer ${
                active
                  ? 'bg-[#1F2634] text-[#F59E0B]'
                  : 'text-[#9CA3AF] hover:text-[#F3F4F6]'
              }`}
            >
              {item.icon}
              <span>{item.label.replace(' Asset', '').replace(' Sync', '')}</span>
            </button>
          );
        })}
      </nav>

      {/* Main Content Area */}
      <main className="relative min-h-0 flex-1 overflow-hidden">
        {activeTab === 'stage' && (
          <div className="flex h-full w-full flex-col overflow-hidden">
            <WorkflowModeBar
              mode={workflowMode}
              onChangeMode={(next) => {
                setWorkflowMode(next);
                if (next === 'manual_pro') {
                  runStageAction((b) => b.applyWorkspaceLayout('director'));
                }
              }}
              hasShots={timeline.shots.length > 0}
              hasVoiceover={Boolean(timeline.audioTracks?.voiceover?.fileName)}
              hasBgm={Boolean(timeline.audioTracks?.bgm?.fileName)}
              onAutoStageScript={() => {
                const candidate =
                  activeScriptDraftRef.current?.text?.trim() ||
                  scripts[0]?.scriptText ||
                  '';
                const candidateTitle =
                  activeScriptDraftRef.current?.title || scripts[0]?.title;
                if (candidate) {
                  void handleAutoStageScript(candidate, candidateTitle);
                } else {
                  setLabInitialTool('thinking');
                  setActiveTab('lab');
                }
              }}
              onGenerateAiVoiceover={() =>
                runStageAction((b) => void b.generateAiVoiceover())
              }
              onSynthQuickBgm={() =>
                runStageAction((b) => void b.synthesizeAudioPreset('tension_drone'))
              }
              onOpenAssetForge={() => setAssetForgeOpen(true)}
              onOpenThumbnailMaker={() => setThumbnailModalOpen(true)}
              onOpenVideoExport={() => runStageAction((b) => b.openVideoExport())}
              onToggleTimeline={() => runStageAction((b) => b.toggleTimeline())}
            />
            <div className="min-h-0 flex-1 overflow-hidden">
              <RobloxStage3D
                characters={characters}
                stageState={stageState}
                timeline={timeline}
                customPoses={customPoses}
                canUndo={canUndo}
                canRedo={canRedo}
                episodeTitle={activeEpisode?.title ?? 'Episode 1: Main Cut'}
                channelHandle={activeChannel?.channelHandle ?? '@BloxForgeStudio'}
                commandBridgeRef={stageBridgeRef}
                onUpdateStage={handleUpdateStage}
                onUpdateTimeline={setTimeline}
                onAddSceneObject={handleAddSceneObject}
                onUpdateSceneObject={handleUpdateSceneObject}
                onCommitHistorySnapshot={handleCommitHistorySnapshot}
                onSaveCustomPose={handleSaveCustomPose}
                onDeleteCustomPose={handleDeleteCustomPose}
                onDuplicateSceneObject={handleDuplicateSceneObject}
                onDeleteSceneObject={handleDeleteSceneObject}
                onUndo={handleUndo}
                onRedo={handleRedo}
                onExportLua={handleExportActiveLua}
                onOpenAssetForge={() => setAssetForgeOpen(true)}
                onOpenThumbnailMaker={() => setThumbnailModalOpen(true)}
                onNotify={showToast}
              />
            </div>
          </div>
        )}

        {activeTab === 'channels' && (
          <ChannelFoldersView
            channels={channels}
            selectedChannelId={selectedChannelId}
            vfxRecipes={INITIAL_VFX_RECIPES}
            voiceEffects={INITIAL_VOICE_EFFECTS}
            onSelectChannel={setSelectedChannelId}
            onAddChannel={handleAddChannel}
            onApplyChannelToStage={(patch) => {
              handleUpdateStage(patch);
              setActiveTab('stage');
              showToast('Applied channel lighting & VFX parameters to 3D Stage.');
            }}
            onExportFolderToDrive={(ch) => {
              setSelectedChannelId(ch.id);
              setActiveTab('drive');
            }}
          />
        )}

        {activeTab === 'vault' && (
          <AssetVaultView
            characters={characters}
            propsList={INITIAL_PROPS}
            vfxRecipes={INITIAL_VFX_RECIPES}
            voiceEffects={INITIAL_VOICE_EFFECTS}
            scripts={scripts}
            channels={channels}
            onAddCharacter={handleAddCharacter}
            onUpdateCharacter={handleUpdateCharacter}
            onUpdateScript={handleUpdateScript}
            onAddScript={handleAddScript}
            onPreviewInStage={(patch) => {
              handleUpdateStage(patch);
              setActiveTab('stage');
            }}
            onSpawnBlenderAsset={handleSpawnBlenderAssetFromVault}
            onNotify={showToast}
            onSendScriptsToCombiner={(brief) => {
              setCombinerBrief(brief);
              setLabInitialTool('thinking');
              setActiveTab('lab');
            }}
            onAutoStageScript={handleAutoStageScript}
          />
        )}

        {activeTab === 'lab' && (
          <AiLabView
            channels={channels}
            initialCombinerBrief={combinerBrief}
            initialSubTool={labInitialTool}
            onSaveExtractedScript={handleAddScript}
            onSaveExtractedChannel={handleAddChannel}
            onAutoStageScript={handleAutoStageScript}
            onActiveScriptChange={handleActiveScriptChange}
          />
        )}

        {activeTab === 'drive' && (
          <DriveSyncView
            user={driveUser}
            accessToken={driveAccessToken}
            isCheckingAuth={isCheckingAuth}
            authNotice={authNotice}
            onSignIn={handleGoogleSignIn}
            onSignOut={handleGoogleSignOut}
            onSessionExpired={handleDriveSessionExpired}
            channels={channels}
            selectedChannelId={selectedChannelId}
            characters={characters}
            propsList={INITIAL_PROPS}
            vfxRecipes={INITIAL_VFX_RECIPES}
            voiceEffects={INITIAL_VOICE_EFFECTS}
            scripts={scripts}
          />
        )}

        {/* Toast Notification */}
        {toast && (
          <div
            role="status"
            aria-live="polite"
            className="pointer-events-none fixed bottom-5 right-5 z-50 flex items-center gap-2 rounded-lg border border-[#252B37] bg-[#141821] px-4 py-2.5 text-xs font-medium text-[#F3F4F6] shadow-xl"
          >
            <CheckCircle2 className="h-4 w-4 text-[#F59E0B]" />
            <span>{toast}</span>
          </div>
        )}

        {/* Quick Command Palette (Ctrl+K / Cmd+K) */}
        <CommandPaletteModal
          open={commandPaletteOpen}
          commands={studioCommands}
          onClose={() => setCommandPaletteOpen(false)}
        />

        {/* Interactive Keyboard Shortcuts Cheat Sheet (?) */}
        <ShortcutsCheatSheetModal
          open={shortcutsOpen}
          onClose={() => setShortcutsOpen(false)}
        />

        {/* 3D Asset Forge · Copy Internet URL · Extract from Video */}
        {assetForgeOpen && (
          <AssetForgeModal
            charactersInScene={stageState.sceneObjects.filter(
              (o) => o.kind === 'character'
            )}
            savedBlueprints={savedBlueprints}
            onSaveBlueprint={handleSaveBlueprint}
            onSpawnProceduralAsset={handleSpawnProceduralAsset}
            onSpawnInternetUrlAsset={handleSpawnInternetUrlAsset}
            onClose={() => setAssetForgeOpen(false)}
            onNotify={showToast}
          />
        )}

        {/* Multi-Project Episode Library */}
        {episodeModalOpen && (
          <EpisodeLibraryModal
            episodes={episodes}
            activeEpisodeId={activeEpisodeId}
            onSelectEpisode={handleSelectEpisode}
            onCreateEpisode={handleCreateEpisode}
            onDuplicateEpisode={handleDuplicateEpisode}
            onRenameEpisode={handleRenameEpisode}
            onDeleteEpisode={handleDeleteEpisode}
            onClose={() => setEpisodeModalOpen(false)}
          />
        )}

        {/* 3D Viral Thumbnail Maker */}
        {thumbnailModalOpen && (
          <ThumbnailMakerModal
            timeline={timeline}
            episodeTitle={activeEpisode?.title ?? 'BloxForge Short'}
            onCaptureFrame={(w, h, t) =>
              stageBridgeRef.current?.captureCleanFrameDataUrl(w, h, t) ?? null
            }
            onClose={() => setThumbnailModalOpen(false)}
            onNotify={showToast}
          />
        )}
      </main>
    </div>
  );
}
