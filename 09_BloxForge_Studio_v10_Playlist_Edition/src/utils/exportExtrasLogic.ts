import type {
  CaptionCue,
  ChannelFolderProfile,
  EnvironmentDioramaId,
  RobloxCharacterAsset,
  StageState,
  TimelineProject,
  VfxRecipeSpec,
} from '../types/studio';
import { LIGHTING_RIG_PRESETS } from './studioLogic';

function pad2(n: number): string {
  return String(Math.max(0, Math.floor(n))).padStart(2, '0');
}

function pad3(n: number): string {
  return String(Math.max(0, Math.floor(n))).padStart(3, '0');
}

export function formatSrtTimestamp(sec: number): string {
  const safe = Math.max(0, Number.isFinite(sec) ? sec : 0);
  const hours = Math.floor(safe / 3600);
  const mins = Math.floor((safe % 3600) / 60);
  const secs = Math.floor(safe % 60);
  const ms = Math.round((safe - Math.floor(safe)) * 1000);
  if (ms === 1000) {
    return formatSrtTimestamp(Math.floor(safe) + 1);
  }
  return `${pad2(hours)}:${pad2(mins)}:${pad2(secs)},${pad3(ms)}`;
}

export function formatVttTimestamp(sec: number): string {
  return formatSrtTimestamp(sec).replace(',', '.');
}

export function generateSrtFromCaptions(cues: CaptionCue[]): string {
  const sorted = [...cues]
    .filter((c) => c.text.trim().length > 0 && c.endSec > c.startSec)
    .sort((a, b) => a.startSec - b.startSec);

  return sorted
    .map((cue, idx) => {
      const speakerPrefix = cue.speaker.trim() ? `${cue.speaker.trim().toUpperCase()}: ` : '';
      return `${idx + 1}\n${formatSrtTimestamp(cue.startSec)} --> ${formatSrtTimestamp(cue.endSec)}\n${speakerPrefix}${cue.text.trim()}`;
    })
    .join('\n\n');
}

export function generateVttFromCaptions(cues: CaptionCue[]): string {
  const sorted = [...cues]
    .filter((c) => c.text.trim().length > 0 && c.endSec > c.startSec)
    .sort((a, b) => a.startSec - b.startSec);

  const body = sorted
    .map((cue) => {
      const speakerPrefix = cue.speaker.trim() ? `<v ${cue.speaker.trim()}>` : '';
      return `${formatVttTimestamp(cue.startSec)} --> ${formatVttTimestamp(cue.endSec)}\n${speakerPrefix}${cue.text.trim()}`;
    })
    .join('\n\n');

  return body ? `WEBVTT\n\n${body}\n` : 'WEBVTT\n';
}

export interface ShortsMetadataPack {
  suggestedTitle: string;
  description: string;
  hashtags: string[];
  tagsCsv: string;
}

export function generateShortsMetadataPack(
  episodeTitle: string,
  timeline: TimelineProject,
  dioramaId: EnvironmentDioramaId,
  channelHandle?: string
): ShortsMetadataPack {
  const cleanTitle = episodeTitle.trim() || 'Roblox 3D Story Short';
  const hookLine = timeline.captionCues[0]?.text?.trim();
  const suggestedTitle = hookLine
    ? `${cleanTitle} — ${hookLine.slice(0, 42)}${hookLine.length > 42 ? '…' : ''} #shorts`
    : `${cleanTitle} | Roblox 3D Animation #shorts`;

  const chapterLines = timeline.shots.slice(0, 8).map((s) => {
    const mins = Math.floor(s.startSec / 60);
    const secs = String(Math.floor(s.startSec % 60)).padStart(2, '0');
    return `${mins}:${secs} ${s.label}`;
  });

  const hashtags = [
    '#roblox',
    '#robloxanimation',
    '#robloxstory',
    '#shorts',
    '#3danimation',
    `#${dioramaId.replace(/_/g, '')}`,
  ];

  const description = [
    `${cleanTitle} — animated in BloxForge Studio (${timeline.shots.length} cinematic shots, ${timeline.fps} FPS).`,
    channelHandle ? `Channel Style: ${channelHandle}` : '',
    chapterLines.length > 0 ? `\nChapters:\n${chapterLines.join('\n')}` : '',
    `\n${hashtags.join(' ')}`,
  ]
    .filter(Boolean)
    .join('\n');

  const tagsCsv = [
    'roblox animation',
    'roblox movie',
    'roblox shorts',
    'roblox story',
    'roblox studio',
    '3d animation',
    cleanTitle.toLowerCase(),
    dioramaId.replace(/_/g, ' '),
  ].join(', ');

  return {
    suggestedTitle,
    description,
    hashtags,
    tagsCsv,
  };
}

/**
 * Richer Roblox Studio Luau export combining Future PBR lighting, full Cinema Timeline
 * Camera CFrame + FOV TweenService choreography, Character Acting keyframe tables, and VFX cues.
 */
export function generateTimelineRobloxLuau(
  channel: ChannelFolderProfile,
  timeline: TimelineProject,
  stageState: StageState,
  character?: RobloxCharacterAsset,
  vfx?: VfxRecipeSpec
): string {
  const rig = LIGHTING_RIG_PRESETS[stageState.lightingPreset ?? channel.defaultLighting];
  const charName = character?.name ?? 'HeroRig';
  const vfxName = vfx?.name ?? 'CinematicVFX';
  const particleRate = vfx?.particleRatePerSec ?? 90;

  const shotEntries = timeline.shots
    .map((s) => {
      const dur = Math.max(0.1, s.endSec - s.startSec).toFixed(2);
      const sp = s.startPos.map((n) => n.toFixed(2)).join(', ');
      const st = s.startTarget.map((n) => n.toFixed(2)).join(', ');
      const ep = s.endPos.map((n) => n.toFixed(2)).join(', ');
      const et = s.endTarget.map((n) => n.toFixed(2)).join(', ');
      return `\t{ label = "${s.label.replace(/"/g, "'")}", startSec = ${s.startSec.toFixed(2)}, duration = ${dur}, startCFrame = CFrame.lookAt(Vector3.new(${sp}), Vector3.new(${st})), endCFrame = CFrame.lookAt(Vector3.new(${ep}), Vector3.new(${et})), startFov = ${s.startFov.toFixed(1)}, endFov = ${s.endFov.toFixed(1)}, effect = "${s.cameraEffect}" },`;
    })
    .join('\n');

  const actingEntries = timeline.characterKeyframes
    .map((kf) => {
      const pos = kf.position.map((n) => n.toFixed(2)).join(', ');
      return `\t{ objectId = "${kf.objectId}", timeSec = ${kf.timeSec.toFixed(2)}, position = Vector3.new(${pos}), rotY = ${kf.rotationY.toFixed(2)}, pose = "${kf.pose}", expression = "${kf.expression}" },`;
    })
    .join('\n');

  const vfxEntries = timeline.vfxClips
    .map(
      (v) =>
        `\t{ label = "${v.label.replace(/"/g, "'")}", startSec = ${v.startSec.toFixed(2)}, endSec = ${v.endSec.toFixed(2)}, vfxType = "${v.vfxType}", intensity = ${v.intensity.toFixed(2)} },`
    )
    .join('\n');

  return `-- BloxForge Studio Full Cinema Export: ${channel.folderName} (${channel.channelHandle})
-- Diorama: ${stageState.dioramaId} | Timeline: ${timeline.shots.length} shots @ ${timeline.fps} FPS (${timeline.durationSec}s)
local Lighting = game:GetService("Lighting")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

-- 1. Configure Cinematic Future Lighting Baseline
Lighting.Technology = Enum.Technology.Future
Lighting.ClockTime = ${rig.robloxClockTime}
Lighting.ExposureCompensation = ${(rig.exposure - 1).toFixed(2)}
Lighting.Brightness = ${rig.keyIntensity.toFixed(2)}
Lighting.ShadowSoftness = 0.25

local atmosphere = Lighting:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere", Lighting)
atmosphere.Density = ${(rig.fogDensity * 10).toFixed(2)}
atmosphere.Haze = 1.4

-- 2. Cinema Timeline Camera Shots (${timeline.shots.length} shots)
local CameraShots = {
${shotEntries || '\t-- No camera shots recorded yet'}
}

-- 3. Character Acting Keyframes (${timeline.characterKeyframes.length} keys)
local CharacterKeyframes = {
${actingEntries || '\t-- No acting keyframes recorded yet'}
}

-- 4. Timed VFX Triggers (${timeline.vfxClips.length} clips)
local VfxCues = {
${vfxEntries || '\t-- No VFX clips recorded yet'}
}

local function playCinemaSequence()
\tlocal camera = Workspace.CurrentCamera
\tif not camera then return end
\tcamera.CameraType = Enum.CameraType.Scriptable
\tfor _, shot in ipairs(CameraShots) do
\t\tcamera.CFrame = shot.startCFrame
\t\tcamera.FieldOfView = shot.startFov
\t\tlocal info = TweenInfo.new(shot.duration, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut)
\t\tlocal tween = TweenService:Create(camera, info, {
\t\t\tCFrame = shot.endCFrame,
\t\t\tFieldOfView = shot.endFov,
\t\t})
\t\ttween:Play()
\t\ttween.Completed:Wait()
\tend
\tcamera.CameraType = Enum.CameraType.Custom
end

-- 5. Attach VFX Emitter (${vfxName}) to ${charName}
local function attachVfx(targetPart: BasePart)
\tlocal emitter = Instance.new("ParticleEmitter")
\temitter.Name = "${vfxName.replace(/"/g, '')}"
\temitter.Rate = ${particleRate}
\temitter.Speed = NumberRange.new(${(vfx?.initialVelocity ?? 6).toFixed(1)}, ${((vfx?.initialVelocity ?? 6) * 1.4).toFixed(1)})
\temitter.Parent = targetPart
\treturn emitter
end

return {
\tPlayCinemaSequence = playCinemaSequence,
\tAttachVfx = attachVfx,
\tCameraShots = CameraShots,
\tCharacterKeyframes = CharacterKeyframes,
\tVfxCues = VfxCues,
\tFPS = ${timeline.fps},
}
`;
}
