import test from 'node:test';
import assert from 'node:assert/strict';
import {
  deriveActiveWorkflowStep,
  filterStudioCommands,
  hasVisitedStudio,
  markStudioVisited,
  STUDIO_ENTERED_STORAGE_KEY,
  STUDIO_SHORTCUT_GROUPS,
  WORKFLOW_STEPS,
  WORKSPACE_LAYOUT_PRESETS,
  type StudioCommandDefinition,
} from './studioErgonomics';

test('WORKSPACE_LAYOUT_PRESETS configure Director, Posing Focus, and Zen Preview cleanly', () => {
  const director = WORKSPACE_LAYOUT_PRESETS.director;
  assert.equal(director.outlinerOpen, true);
  assert.equal(director.timelineExpanded, true);
  assert.equal(director.dockOpen, false);

  const posing = WORKSPACE_LAYOUT_PRESETS.posing;
  assert.equal(posing.outlinerOpen, false);
  assert.equal(posing.poseEditorOpen, true);
  assert.equal(posing.dockTab, 'motion');

  const zen = WORKSPACE_LAYOUT_PRESETS.zen;
  assert.equal(zen.outlinerOpen, false);
  assert.equal(zen.dockOpen, false);
  assert.equal(zen.timelineExpanded, false);
  assert.equal(zen.aspectPreset, '9:16');
});

test('filterStudioCommands matches multi-token queries across titles, categories, and keywords', () => {
  const commands: StudioCommandDefinition[] = [
    {
      id: 'aspect-9-16',
      title: 'Switch to 9:16 Shorts',
      subtitle: 'Lock vertical 1080×1920 framing',
      category: 'Viewport & Framing',
      keywords: ['vertical', 'tiktok', 'youtube', 'shorts', '9:16'],
    },
    {
      id: 'lighting-storm',
      title: 'Apply Storm Betrayal Lighting',
      subtitle: '7800K cool storm rig with teal rim',
      category: 'Lighting & Sets',
      keywords: ['rain', 'mood', '7800k', 'storm'],
    },
    {
      id: 'export-video',
      title: 'Export Video',
      subtitle: 'Render .WebM or lossless PNG sequence .ZIP',
      category: 'Timeline & Export',
      keywords: ['render', 'mp4', 'webm', 'png', 'zip'],
    },
  ];

  assert.equal(filterStudioCommands(commands, '').length, 3);
  const shorts = filterStudioCommands(commands, '9:16 shorts');
  assert.equal(shorts[0]?.id, 'aspect-9-16');

  const storm = filterStudioCommands(commands, 'storm lighting');
  assert.equal(storm[0]?.id, 'lighting-storm');

  const empty = filterStudioCommands(commands, 'nonexistent-xyz');
  assert.equal(empty.length, 0);
});

test('deriveActiveWorkflowStep tracks all 4 guided workflow phases accurately', () => {
  assert.equal(WORKFLOW_STEPS.length, 4);
  assert.equal(
    deriveActiveWorkflowStep({
      videoExportOpen: true,
      timelineExpanded: true,
      timelineMode: true,
      hasAudioLoaded: true,
      aspectPreset: '9:16',
      dockTab: 'lighting',
    }),
    'export'
  );
  assert.equal(
    deriveActiveWorkflowStep({
      videoExportOpen: false,
      timelineExpanded: true,
      timelineMode: true,
      hasAudioLoaded: true,
      aspectPreset: 'free',
      dockTab: 'lighting',
    }),
    'audio'
  );
  assert.equal(
    deriveActiveWorkflowStep({
      videoExportOpen: false,
      timelineExpanded: true,
      timelineMode: false,
      hasAudioLoaded: false,
      aspectPreset: 'free',
      dockTab: 'lighting',
    }),
    'timeline'
  );
  assert.equal(
    deriveActiveWorkflowStep({
      videoExportOpen: false,
      timelineExpanded: false,
      timelineMode: false,
      hasAudioLoaded: false,
      aspectPreset: 'free',
      dockTab: 'lighting',
    }),
    'stage'
  );
});

test('hasVisitedStudio and markStudioVisited persist bloxforge_entered_v1 in storage', () => {
  const mem = new Map<string, string>();
  const mockStorage = {
    getItem: (k: string) => mem.get(k) ?? null,
    setItem: (k: string, v: string) => {
      mem.set(k, v);
    },
  };

  assert.equal(hasVisitedStudio(mockStorage), false);
  markStudioVisited(mockStorage);
  assert.equal(mem.get(STUDIO_ENTERED_STORAGE_KEY), '1');
  assert.equal(hasVisitedStudio(mockStorage), true);
  assert.equal(STUDIO_SHORTCUT_GROUPS.length, 4);
});
