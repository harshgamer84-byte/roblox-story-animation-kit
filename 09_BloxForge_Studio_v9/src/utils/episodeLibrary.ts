import type { EpisodeRecord, StageState, TimelineProject } from '../types/studio';

export const EPISODES_STORAGE_KEY = 'bloxforge_episodes_v1';

export function createEpisodeRecord(params: {
  id?: string;
  title: string;
  selectedChannelId: string;
  stageState: StageState;
  timeline: TimelineProject;
}): EpisodeRecord {
  return {
    id:
      params.id ??
      `ep-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`,
    title: params.title.trim() || 'Untitled Episode',
    updatedAt: new Date().toISOString(),
    selectedChannelId: params.selectedChannelId,
    stageState: structuredClone(params.stageState),
    timeline: structuredClone(params.timeline),
  };
}

export function upsertEpisodeRecord(
  episodes: EpisodeRecord[],
  record: EpisodeRecord
): EpisodeRecord[] {
  const existingIdx = episodes.findIndex((e) => e.id === record.id);
  const stamped: EpisodeRecord = {
    ...record,
    updatedAt: new Date().toISOString(),
  };
  if (existingIdx === -1) {
    return [stamped, ...episodes].slice(0, 24);
  }
  const next = [...episodes];
  next[existingIdx] = stamped;
  return next;
}

export function duplicateEpisodeRecord(
  episodes: EpisodeRecord[],
  sourceId: string
): { episodes: EpisodeRecord[]; created: EpisodeRecord | null } {
  const src = episodes.find((e) => e.id === sourceId);
  if (!src) return { episodes, created: null };
  const created = createEpisodeRecord({
    title: `${src.title} (Copy)`,
    selectedChannelId: src.selectedChannelId,
    stageState: src.stageState,
    timeline: src.timeline,
  });
  return {
    episodes: [created, ...episodes].slice(0, 24),
    created,
  };
}

export function renameEpisodeRecord(
  episodes: EpisodeRecord[],
  id: string,
  nextTitle: string
): EpisodeRecord[] {
  const clean = nextTitle.trim();
  if (!clean) return episodes;
  return episodes.map((e) =>
    e.id === id ? { ...e, title: clean, updatedAt: new Date().toISOString() } : e
  );
}

export function deleteEpisodeRecord(
  episodes: EpisodeRecord[],
  id: string
): EpisodeRecord[] {
  if (episodes.length <= 1) return episodes;
  return episodes.filter((e) => e.id !== id);
}

export function loadEpisodesFromStorage(fallback: EpisodeRecord): EpisodeRecord[] {
  try {
    const raw = window.localStorage.getItem(EPISODES_STORAGE_KEY);
    if (!raw) return [fallback];
    const parsed = JSON.parse(raw) as unknown;
    if (!Array.isArray(parsed) || parsed.length === 0) return [fallback];
    const valid = parsed.filter(
      (item): item is EpisodeRecord =>
        Boolean(item) &&
        typeof item === 'object' &&
        typeof (item as EpisodeRecord).id === 'string' &&
        typeof (item as EpisodeRecord).title === 'string' &&
        Boolean((item as EpisodeRecord).stageState) &&
        Boolean((item as EpisodeRecord).timeline)
    );
    return valid.length > 0 ? valid : [fallback];
  } catch {
    return [fallback];
  }
}

export function saveEpisodesToStorage(episodes: EpisodeRecord[]): void {
  try {
    window.localStorage.setItem(EPISODES_STORAGE_KEY, JSON.stringify(episodes));
  } catch {
    // Ignore storage quota errors cleanly
  }
}
