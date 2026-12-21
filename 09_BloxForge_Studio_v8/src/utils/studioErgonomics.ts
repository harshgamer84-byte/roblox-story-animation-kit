import type { AspectRatioPreset } from './videoExportEngine';

export const STUDIO_ENTERED_STORAGE_KEY = 'bloxforge_entered_v1';

export type WorkspaceLayoutPresetId = 'director' | 'posing' | 'zen';
export type WorkflowStepId = 'stage' | 'timeline' | 'audio' | 'export';

export interface WorkspaceLayoutConfig {
  id: WorkspaceLayoutPresetId;
  label: string;
  shortLabel: string;
  description: string;
  outlinerOpen: boolean;
  dockOpen: boolean;
  dockTab: 'lighting' | 'cast' | 'motion' | 'vfx' | 'camera';
  poseEditorOpen: boolean;
  timelineExpanded: boolean;
  aspectPreset: AspectRatioPreset;
  showSafeZones: boolean;
}

export const WORKSPACE_LAYOUT_PRESETS: Record<WorkspaceLayoutPresetId, WorkspaceLayoutConfig> = {
  director: {
    id: 'director',
    label: 'Director Mode',
    shortLabel: 'Director',
    description: 'Explorer Outliner + 3D Viewport + Multi-Track Cinema Timeline',
    outlinerOpen: true,
    dockOpen: false,
    dockTab: 'lighting',
    poseEditorOpen: false,
    timelineExpanded: true,
    aspectPreset: 'free',
    showSafeZones: false,
  },
  posing: {
    id: 'posing',
    label: 'Posing Focus',
    shortLabel: 'Posing',
    description: 'Full 3D Viewport + R15 Articulated Bone & Face Pose Inspector',
    outlinerOpen: false,
    dockOpen: true,
    dockTab: 'motion',
    poseEditorOpen: true,
    timelineExpanded: false,
    aspectPreset: 'free',
    showSafeZones: false,
  },
  zen: {
    id: 'zen',
    label: 'Zen Preview',
    shortLabel: 'Zen 9:16',
    description: 'Clean fullscreen 9:16 vertical Shorts playback with panels hidden',
    outlinerOpen: false,
    dockOpen: false,
    dockTab: 'camera',
    poseEditorOpen: false,
    timelineExpanded: false,
    aspectPreset: '9:16',
    showSafeZones: false,
  },
};

export interface WorkflowStepDefinition {
  id: WorkflowStepId;
  stepNumber: number;
  label: string;
  shortLabel: string;
  tooltip: string;
}

export const WORKFLOW_STEPS: WorkflowStepDefinition[] = [
  {
    id: 'stage',
    stepNumber: 1,
    label: 'Stage & Cast',
    shortLabel: 'Stage & Cast',
    tooltip: 'Step 1: Choose story set, spawn Roblox characters/props, and set lighting',
  },
  {
    id: 'timeline',
    stepNumber: 2,
    label: 'Timeline & Acting',
    shortLabel: 'Timeline & Acting',
    tooltip: 'Step 2: Sequence camera shots, character poses, and lighting keyframes (T / K)',
  },
  {
    id: 'audio',
    stepNumber: 3,
    label: 'Audio & Captions',
    shortLabel: 'Audio & Captions',
    tooltip: 'Step 3: Import voiceover/BGM for auto lip-sync and preview 9:16 pop-word captions',
  },
  {
    id: 'export',
    stepNumber: 4,
    label: 'Export Video',
    shortLabel: 'Export Video',
    tooltip: 'Step 4: Render .WebM cinema video or lossless PNG frame sequence (.ZIP)',
  },
];

export function deriveActiveWorkflowStep(ctx: {
  videoExportOpen: boolean;
  timelineExpanded: boolean;
  timelineMode: boolean;
  hasAudioLoaded: boolean;
  aspectPreset: AspectRatioPreset;
  dockTab: string;
}): WorkflowStepId {
  if (ctx.videoExportOpen) return 'export';
  if (ctx.hasAudioLoaded || (ctx.aspectPreset === '9:16' && ctx.timelineMode)) {
    return 'audio';
  }
  if (ctx.timelineExpanded || ctx.timelineMode) return 'timeline';
  if (ctx.dockTab === 'camera') return 'export';
  return 'stage';
}

export interface StudioCommandDefinition {
  id: string;
  title: string;
  subtitle: string;
  category: 'Viewport & Framing' | 'Scene & Assets' | 'Lighting & Sets' | 'Timeline & Export' | 'Workspace & Views';
  shortcut?: string;
  keywords: string[];
}

export function filterStudioCommands<T extends StudioCommandDefinition>(
  commands: T[],
  rawQuery: string
): T[] {
  const query = rawQuery.trim().toLowerCase();
  if (!query) return commands;

  const tokens = query.split(/\s+/).filter(Boolean);
  const scored: Array<{ cmd: T; score: number }> = [];

  for (const cmd of commands) {
    const titleLower = cmd.title.toLowerCase();
    const catLower = cmd.category.toLowerCase();
    const subLower = cmd.subtitle.toLowerCase();
    const kwJoined = cmd.keywords.join(' ').toLowerCase();
    const haystack = `${titleLower} ${subLower} ${catLower} ${kwJoined} ${(cmd.shortcut ?? '').toLowerCase()}`;

    let allMatched = true;
    let score = 0;
    for (const token of tokens) {
      if (!haystack.includes(token)) {
        allMatched = false;
        break;
      }
      if (titleLower.startsWith(token)) score += 30;
      else if (titleLower.includes(token)) score += 18;
      else if (kwJoined.includes(token)) score += 12;
      else if (catLower.includes(token)) score += 8;
      else score += 5;
    }

    if (allMatched) {
      if (titleLower === query) score += 50;
      scored.push({ cmd, score });
    }
  }

  return scored
    .sort((a, b) => b.score - a.score || a.cmd.title.localeCompare(b.cmd.title))
    .map((entry) => entry.cmd);
}

export interface ShortcutEntry {
  keys: string[];
  action: string;
}

export interface ShortcutGroup {
  id: string;
  title: string;
  items: ShortcutEntry[];
}

export const STUDIO_SHORTCUT_GROUPS: ShortcutGroup[] = [
  {
    id: 'viewport',
    title: 'Viewport & Workspace',
    items: [
      { keys: ['Ctrl', 'K'], action: 'Open Quick Command Palette' },
      { keys: ['?'], action: 'Toggle Keyboard Shortcuts Cheat Sheet' },
      { keys: ['H'], action: 'Show / Hide Bottom Control Dock' },
      { keys: ['Ctrl', 'Z'], action: 'Undo last scene edit' },
      { keys: ['Ctrl', 'Shift', 'Z'], action: 'Redo scene edit' },
      { keys: ['Del'], action: 'Delete selected unlocked object' },
    ],
  },
  {
    id: 'gizmos',
    title: '3D Transform Gizmos',
    items: [
      { keys: ['Q'], action: 'Select tool (pick actors & props)' },
      { keys: ['W'], action: 'Move / Translate gizmo' },
      { keys: ['E'], action: 'Rotate gizmo' },
      { keys: ['R'], action: 'Scale gizmo' },
      { keys: ['X'], action: 'Toggle Snap-to-Grid (0.25m / 15°)' },
      { keys: ['F'], action: 'Focus camera on selected object' },
    ],
  },
  {
    id: 'timeline',
    title: 'Timeline & Acting',
    items: [
      { keys: ['Space'], action: 'Play / Pause Timeline & synced Audio' },
      { keys: ['T'], action: 'Expand / Collapse Multi-Track Timeline' },
      { keys: ['K'], action: 'Keyframe Camera + Active Character at playhead' },
      { keys: ['←', '→'], action: 'Step backward / forward 1 frame' },
      { keys: ['Shift', '←/→'], action: 'Jump backward / forward 10 frames' },
      { keys: ['Home'], action: 'Jump playhead to 00:00.00' },
    ],
  },
  {
    id: 'camera',
    title: 'Camera & Framing',
    items: [
      { keys: ['1'], action: 'Camera Preset: Hero 3/4' },
      { keys: ['2'], action: 'Camera Preset: Face Close-Up' },
      { keys: ['3'], action: 'Camera Preset: Low Dramatic Angle' },
      { keys: ['4'], action: 'Camera Preset: Wide Diorama' },
      { keys: ['G'], action: 'Toggle Shorts Safe-Zones & Rule-of-Thirds' },
      { keys: ['Drag'], action: 'Left-orbit · Right-pan · Scroll-zoom' },
    ],
  },
];

export function hasVisitedStudio(storage: Pick<Storage, 'getItem'> | null | undefined): boolean {
  if (!storage) return false;
  try {
    return storage.getItem(STUDIO_ENTERED_STORAGE_KEY) === '1';
  } catch {
    return false;
  }
}

export function markStudioVisited(storage: Pick<Storage, 'setItem'> | null | undefined): void {
  if (!storage) return;
  try {
    storage.setItem(STUDIO_ENTERED_STORAGE_KEY, '1');
  } catch {
    // Ignore restricted storage environments
  }
}
