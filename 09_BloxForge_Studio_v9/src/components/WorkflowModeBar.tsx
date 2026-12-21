import React from 'react';
import {
  CheckCircle2,
  Compass,
  Download,
  Film,
  Hammer,
  Image as ImageIcon,
  Mic,
  Music2,
  Sliders,
  Sparkles,
  Wand2,
} from 'lucide-react';
import type { StudioWorkflowMode } from '../types/studio';

interface WorkflowModeBarProps {
  mode: StudioWorkflowMode;
  onChangeMode: (next: StudioWorkflowMode) => void;
  hasShots: boolean;
  hasVoiceover: boolean;
  hasBgm: boolean;
  onAutoStageScript: () => void;
  onGenerateAiVoiceover: () => void;
  onSynthQuickBgm: () => void;
  onOpenAssetForge: () => void;
  onOpenThumbnailMaker: () => void;
  onOpenVideoExport: () => void;
  onToggleTimeline: () => void;
}

export const WorkflowModeBar: React.FC<WorkflowModeBarProps> = ({
  mode,
  onChangeMode,
  hasShots,
  hasVoiceover,
  hasBgm,
  onAutoStageScript,
  onGenerateAiVoiceover,
  onSynthQuickBgm,
  onOpenAssetForge,
  onOpenThumbnailMaker,
  onOpenVideoExport,
  onToggleTimeline,
}) => {
  return (
    <div
      data-testid="workflow-mode-bar"
      data-workflow-mode={mode}
      className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1E2430] bg-[#0D1017] px-3 py-1.5 text-[11px]"
    >
      {/* Left: Instant 3-Mode Hopper */}
      <div
        role="tablist"
        aria-label="Director workflow mode"
        className="inline-flex items-center rounded-md border border-[#252B37] bg-[#090B10] p-0.5"
      >
        {[
          { id: 'auto_director' as const, label: 'Auto-Director', icon: Wand2 },
          { id: 'guided_wizard' as const, label: 'Guided Wizard', icon: Compass },
          { id: 'manual_pro' as const, label: 'Manual Pro', icon: Sliders },
        ].map((item) => {
          const Icon = item.icon;
          const active = mode === item.id;
          return (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={active}
              data-testid={`workflow-mode-${item.id}`}
              onClick={() => onChangeMode(item.id)}
              className={`inline-flex items-center gap-1 rounded px-2 py-1 text-[11px] font-medium cursor-pointer transition-colors ${
                active
                  ? 'bg-amber-500 text-slate-950 font-semibold'
                  : 'text-[#9AA3B5] hover:text-white'
              }`}
            >
              <Icon className="h-3 w-3" />
              <span>{item.label}</span>
            </button>
          );
        })}
      </div>

      {/* Right: Mode-Specific Quick Controls */}
      {mode === 'auto_director' && (
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={onAutoStageScript}
            className="inline-flex items-center gap-1 rounded-md border border-amber-500/50 bg-amber-500/15 px-2.5 py-1 font-semibold text-amber-200 hover:bg-amber-500/25 cursor-pointer"
          >
            <Sparkles className="h-3 w-3" />
            <span>1. Auto-Stage Script</span>
          </button>
          <button
            type="button"
            onClick={onGenerateAiVoiceover}
            className="inline-flex items-center gap-1 rounded-md border border-cyan-500/45 bg-cyan-500/12 px-2.5 py-1 font-medium text-cyan-200 hover:bg-cyan-500/22 cursor-pointer"
          >
            <Mic className="h-3 w-3" />
            <span>2. AI Voice + Lip-Sync</span>
          </button>
          <button
            type="button"
            onClick={onSynthQuickBgm}
            className="inline-flex items-center gap-1 rounded-md border border-indigo-500/45 bg-indigo-500/12 px-2.5 py-1 font-medium text-indigo-200 hover:bg-indigo-500/22 cursor-pointer"
          >
            <Music2 className="h-3 w-3" />
            <span>3. Synth BGM</span>
          </button>
          <button
            type="button"
            onClick={onOpenThumbnailMaker}
            className="inline-flex items-center gap-1 rounded-md border border-[#2A3142] bg-[#141821] px-2.5 py-1 font-medium text-slate-200 hover:border-amber-400 cursor-pointer"
          >
            <ImageIcon className="h-3 w-3 text-amber-400" />
            <span>4. Thumbnail</span>
          </button>
          <button
            type="button"
            onClick={onOpenVideoExport}
            className="inline-flex items-center gap-1 rounded-md bg-amber-500 px-2.5 py-1 font-semibold text-slate-950 hover:bg-amber-400 cursor-pointer"
          >
            <Download className="h-3 w-3" />
            <span>5. Export Short</span>
          </button>
        </div>
      )}

      {mode === 'guided_wizard' && (
        <div className="flex flex-wrap items-center gap-1.5">
          {[
            {
              label: '1. Forge / Import 3D',
              done: false,
              onClick: onOpenAssetForge,
            },
            {
              label: '2. Stage & Timeline',
              done: hasShots,
              onClick: onToggleTimeline,
            },
            {
              label: '3. Voice & BGM',
              done: hasVoiceover || hasBgm,
              onClick: onGenerateAiVoiceover,
            },
            {
              label: '4. Cover & Export',
              done: false,
              onClick: onOpenVideoExport,
            },
          ].map((step) => (
            <button
              key={step.label}
              type="button"
              onClick={step.onClick}
              className={`inline-flex items-center gap-1 rounded-md border px-2 py-1 font-medium cursor-pointer transition-colors ${
                step.done
                  ? 'border-emerald-500/45 bg-emerald-500/12 text-emerald-200'
                  : 'border-[#252B37] bg-[#141821] text-slate-200 hover:border-amber-400/60'
              }`}
            >
              {step.done && <CheckCircle2 className="h-3 w-3 text-emerald-400" />}
              <span>{step.label}</span>
            </button>
          ))}
        </div>
      )}

      {mode === 'manual_pro' && (
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={onOpenAssetForge}
            className="inline-flex items-center gap-1 rounded border border-cyan-500/40 bg-cyan-500/10 px-2 py-1 text-cyan-200 hover:bg-cyan-500/20 cursor-pointer"
          >
            <Hammer className="h-3 w-3" />
            <span>3D Forge</span>
          </button>
          <button
            type="button"
            onClick={onToggleTimeline}
            className="inline-flex items-center gap-1 rounded border border-[#2A3142] bg-[#141821] px-2 py-1 text-slate-200 hover:border-amber-400 cursor-pointer"
          >
            <Film className="h-3 w-3 text-amber-400" />
            <span>Timeline</span>
          </button>
          <button
            type="button"
            onClick={onOpenThumbnailMaker}
            className="inline-flex items-center gap-1 rounded border border-[#2A3142] bg-[#141821] px-2 py-1 text-slate-200 hover:border-amber-400 cursor-pointer"
          >
            <ImageIcon className="h-3 w-3 text-amber-400" />
            <span>Thumbnail</span>
          </button>
          <button
            type="button"
            onClick={onOpenVideoExport}
            className="inline-flex items-center gap-1 rounded border border-amber-500/50 bg-amber-500/15 px-2 py-1 font-semibold text-amber-200 hover:bg-amber-500/25 cursor-pointer"
          >
            <Download className="h-3 w-3" />
            <span>Export</span>
          </button>
        </div>
      )}
    </div>
  );
};
