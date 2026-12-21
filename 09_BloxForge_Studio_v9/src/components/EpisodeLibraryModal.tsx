import React, { useState } from 'react';
import {
  Check,
  Copy,
  Film,
  FolderPlus,
  Pencil,
  Trash2,
  X,
} from 'lucide-react';
import type { EpisodeRecord } from '../types/studio';

interface EpisodeLibraryModalProps {
  episodes: EpisodeRecord[];
  activeEpisodeId: string;
  onSelectEpisode: (id: string) => void;
  onCreateEpisode: (title: string) => void;
  onDuplicateEpisode: (id: string) => void;
  onRenameEpisode: (id: string, nextTitle: string) => void;
  onDeleteEpisode: (id: string) => void;
  onClose: () => void;
}

export const EpisodeLibraryModal: React.FC<EpisodeLibraryModalProps> = ({
  episodes,
  activeEpisodeId,
  onSelectEpisode,
  onCreateEpisode,
  onDuplicateEpisode,
  onRenameEpisode,
  onDeleteEpisode,
  onClose,
}) => {
  const [newTitle, setNewTitle] = useState('');
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState('');

  const handleCreate = () => {
    const title = newTitle.trim() || `Episode ${episodes.length + 1}`;
    onCreateEpisode(title);
    setNewTitle('');
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Multi-Project Episode Library"
      data-testid="episode-library-modal"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4"
    >
      <div className="flex w-full max-w-2xl flex-col overflow-hidden rounded-xl border border-[#252B37] bg-[#11151E] text-[#F3F4F6] shadow-2xl max-h-[84vh]">
        <div className="flex items-center justify-between border-b border-[#252B37] bg-[#0E1117] px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-7 w-7 items-center justify-center rounded-md bg-amber-500 text-[#0B0D12]">
              <Film className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-white">
                Episode &amp; Project Library ({episodes.length})
              </h2>
              <p className="text-[11px] text-[#9AA3B5]">
                Switch instantly between saved Roblox Shorts — each episode keeps its own 3D stage, cast, and timeline
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close Episode Library"
            className="rounded-md p-1.5 text-[#9AA3B5] hover:bg-[#1B212E] hover:text-white cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="border-b border-[#1E2430] bg-[#0B0D12] px-5 py-3">
          <div className="flex gap-2">
            <input
              type="text"
              aria-label="New episode title"
              data-testid="new-episode-title-input"
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') handleCreate();
              }}
              placeholder="New episode name (e.g. Ep 2: Arctic Betrayal)"
              className="flex-1 rounded-md border border-[#2A3142] bg-[#141821] px-3 py-1.5 text-xs text-white placeholder:text-slate-500"
            />
            <button
              type="button"
              data-testid="create-episode-btn"
              onClick={handleCreate}
              className="inline-flex items-center gap-1.5 rounded-md bg-amber-500 px-3.5 py-1.5 text-xs font-semibold text-slate-950 hover:bg-amber-400 cursor-pointer"
            >
              <FolderPlus className="h-3.5 w-3.5" />
              <span>New Episode</span>
            </button>
          </div>
        </div>

        <div className="flex-1 space-y-2 overflow-y-auto p-5">
          {episodes.map((ep) => {
            const isActive = ep.id === activeEpisodeId;
            const isEditing = editingId === ep.id;
            return (
              <div
                key={ep.id}
                data-testid={`episode-card-${ep.id}`}
                className={`flex flex-wrap items-center justify-between gap-2 rounded-lg border px-3.5 py-2.5 transition-colors ${
                  isActive
                    ? 'border-amber-500/70 bg-amber-500/12'
                    : 'border-[#252B37] bg-[#0B0D12] hover:border-[#3A4356]'
                }`}
              >
                <div className="min-w-0 flex-1">
                  {isEditing ? (
                    <div className="flex items-center gap-1.5">
                      <input
                        type="text"
                        aria-label="Rename episode"
                        value={editDraft}
                        onChange={(e) => setEditDraft(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') {
                            onRenameEpisode(ep.id, editDraft);
                            setEditingId(null);
                          }
                        }}
                        className="rounded border border-amber-500/60 bg-[#141821] px-2 py-0.5 text-xs text-white"
                      />
                      <button
                        type="button"
                        onClick={() => {
                          onRenameEpisode(ep.id, editDraft);
                          setEditingId(null);
                        }}
                        aria-label="Save episode name"
                        className="rounded bg-amber-500 p-1 text-slate-950 cursor-pointer"
                      >
                        <Check className="h-3 w-3" />
                      </button>
                    </div>
                  ) : (
                    <div className="flex items-center gap-2">
                      <span className="truncate text-xs font-semibold text-white">
                        {ep.title}
                      </span>
                      {isActive && (
                        <span className="rounded bg-amber-500/25 px-1.5 py-0.5 text-[10px] font-semibold text-amber-300">
                          Active
                        </span>
                      )}
                    </div>
                  )}
                  <div className="mt-0.5 text-[11px] text-[#9AA3B5]">
                    {ep.stageState.dioramaId.replace(/_/g, ' ')} · {ep.timeline.shots.length} shots ·{' '}
                    {ep.timeline.durationSec}s · {ep.stageState.sceneObjects.length} objects
                  </div>
                </div>

                <div className="flex items-center gap-1.5 shrink-0">
                  {!isActive && (
                    <button
                      type="button"
                      onClick={() => {
                        onSelectEpisode(ep.id);
                        onClose();
                      }}
                      className="rounded-md bg-amber-500 px-2.5 py-1 text-[11px] font-semibold text-slate-950 hover:bg-amber-400 cursor-pointer"
                    >
                      Open
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      setEditingId(ep.id);
                      setEditDraft(ep.title);
                    }}
                    aria-label={`Rename ${ep.title}`}
                    title="Rename episode"
                    className="rounded p-1.5 text-slate-400 hover:bg-[#1A202D] hover:text-white cursor-pointer"
                  >
                    <Pencil className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onDuplicateEpisode(ep.id)}
                    aria-label={`Duplicate ${ep.title}`}
                    title="Duplicate episode"
                    className="rounded p-1.5 text-slate-400 hover:bg-[#1A202D] hover:text-white cursor-pointer"
                  >
                    <Copy className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    disabled={episodes.length <= 1}
                    onClick={() => onDeleteEpisode(ep.id)}
                    aria-label={`Delete ${ep.title}`}
                    title={episodes.length <= 1 ? 'Keep at least one episode' : 'Delete episode'}
                    className="rounded p-1.5 text-slate-400 hover:bg-rose-500/20 hover:text-rose-300 disabled:opacity-30 cursor-pointer"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
