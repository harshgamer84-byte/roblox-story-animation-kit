import React, { useRef, useState } from 'react';
import {
  Check,
  Copy,
  Film,
  Globe,
  Hammer,
  Hand,
  Loader2,
  Plus,
  Sparkles,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import type {
  HandAttachSocket,
  ProceduralAssetBlueprint,
  ProceduralPartShape,
  SceneObject,
} from '../types/studio';
import {
  CURATED_INTERNET_3D_ASSETS,
  FORGE_STARTER_BLUEPRINTS,
  normalizeProceduralBlueprint,
  validateExternalAssetUrl,
} from '../utils/assetForgeLogic';

type ForgeTabId = 'create' | 'internet' | 'video';

interface AssetForgeModalProps {
  charactersInScene: SceneObject[];
  savedBlueprints: ProceduralAssetBlueprint[];
  onSaveBlueprint: (bp: ProceduralAssetBlueprint) => void;
  onSpawnProceduralAsset: (
    bp: ProceduralAssetBlueprint,
    attach?: { targetObjectId: string; hand: HandAttachSocket }
  ) => void;
  onSpawnInternetUrlAsset: (
    url: string,
    name: string,
    attach?: { targetObjectId: string; hand: HandAttachSocket }
  ) => void;
  onClose: () => void;
  onNotify: (msg: string) => void;
}

const SHAPE_OPTIONS: ProceduralPartShape[] = [
  'box',
  'cylinder',
  'sphere',
  'cone',
  'torus',
  'capsule',
];

async function sampleVideoFramesClientSide(file: File, maxFrames = 3): Promise<string[]> {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file);
    const video = document.createElement('video');
    video.muted = true;
    video.playsInline = true;
    video.preload = 'auto';
    video.src = url;

    const cleanup = () => {
      URL.revokeObjectURL(url);
    };

    const failTimer = window.setTimeout(() => {
      cleanup();
      resolve([]);
    }, 6000);

    video.onerror = () => {
      window.clearTimeout(failTimer);
      cleanup();
      resolve([]);
    };

    video.onloadedmetadata = async () => {
      try {
        const dur = Number.isFinite(video.duration) && video.duration > 0 ? video.duration : 2;
        const w = Math.min(640, video.videoWidth || 640);
        const h = Math.min(360, video.videoHeight || 360);
        const canvas = document.createElement('canvas');
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext('2d');
        if (!ctx) {
          window.clearTimeout(failTimer);
          cleanup();
          resolve([]);
          return;
        }
        const frames: string[] = [];
        for (let i = 0; i < maxFrames; i++) {
          const targetT = Math.min(dur - 0.05, Math.max(0.05, (dur * (i + 0.5)) / maxFrames));
          await new Promise<void>((resSeek) => {
            const onSeeked = () => {
              video.removeEventListener('seeked', onSeeked);
              resSeek();
            };
            video.addEventListener('seeked', onSeeked);
            video.currentTime = targetT;
          });
          ctx.drawImage(video, 0, 0, w, h);
          frames.push(canvas.toDataURL('image/jpeg', 0.78));
        }
        window.clearTimeout(failTimer);
        cleanup();
        resolve(frames);
      } catch {
        window.clearTimeout(failTimer);
        cleanup();
        resolve([]);
      }
    };
  });
}

export const AssetForgeModal: React.FC<AssetForgeModalProps> = ({
  charactersInScene,
  savedBlueprints,
  onSaveBlueprint,
  onSpawnProceduralAsset,
  onSpawnInternetUrlAsset,
  onClose,
  onNotify,
}) => {
  const [activeTab, setActiveTab] = useState<ForgeTabId>('create');
  const [attachSelection, setAttachSelection] = useState<string>('');

  // Tab 1: Create / Forge 3D Asset
  const [forgePrompt, setForgePrompt] = useState('');
  const [isForgingAi, setIsForgingAi] = useState(false);
  const [activeBlueprint, setActiveBlueprint] = useState<ProceduralAssetBlueprint>(
    () => structuredClone(FORGE_STARTER_BLUEPRINTS[0])
  );

  // Tab 2: Internet 3D URL Importer
  const [internetUrl, setInternetUrl] = useState('');
  const [internetName, setInternetName] = useState('');
  const [urlError, setUrlError] = useState<string | null>(null);
  const [copiedUrlId, setCopiedUrlId] = useState<string | null>(null);

  // Tab 3: Video-to-3D Asset Extractor
  const videoInputRef = useRef<HTMLInputElement | null>(null);
  const [videoFile, setVideoFile] = useState<File | null>(null);
  const [videoHint, setVideoHint] = useState('');
  const [isExtractingVideo, setIsExtractingVideo] = useState(false);
  const [videoSummary, setVideoSummary] = useState<string | null>(null);
  const [extractedAssets, setExtractedAssets] = useState<ProceduralAssetBlueprint[]>([]);

  const parseAttachOption = (): { targetObjectId: string; hand: HandAttachSocket } | undefined => {
    if (!attachSelection) return undefined;
    const [targetObjectId, hand] = attachSelection.split('|');
    if (!targetObjectId) return undefined;
    return { targetObjectId, hand: (hand as HandAttachSocket) || 'right' };
  };

  const handleForgeWithAi = async () => {
    if (forgePrompt.trim().length < 3) {
      onNotify('Describe the 3D asset you want to forge (at least 3 characters).');
      return;
    }
    setIsForgingAi(true);
    try {
      const resp = await fetch('/api/ai/forge-3d-asset', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: forgePrompt.trim() }),
      });
      const data = (await resp.json().catch(() => ({}))) as {
        blueprint?: ProceduralAssetBlueprint;
        sourceUsed?: string;
        error?: string;
      };
      if (!resp.ok || !data.blueprint) {
        onNotify(data.error || 'Could not generate 3D asset blueprint.');
        return;
      }
      const clean = normalizeProceduralBlueprint(data.blueprint, 'ai_prompt');
      setActiveBlueprint(clean);
      onNotify(`Forged "${clean.name}" (${clean.parts.length} PBR 3D parts).`);
    } catch (err) {
      onNotify(err instanceof Error ? err.message : 'Forge request failed.');
    } finally {
      setIsForgingAi(false);
    }
  };

  const handleImportInternetUrl = (targetUrl = internetUrl, targetName = internetName) => {
    setUrlError(null);
    const check = validateExternalAssetUrl(targetUrl);
    if (!check.valid || !check.normalizedUrl) {
      setUrlError(check.error || 'Invalid URL.');
      return;
    }
    const derivedName =
      targetName.trim() ||
      check.normalizedUrl
        .split('/')
        .pop()
        ?.replace(/\.(glb|gltf)(\?.*)?$/i, '')
        ?.replace(/[-_]+/g, ' ') ||
      'Internet 3D Asset';

    onSpawnInternetUrlAsset(check.normalizedUrl, derivedName, parseAttachOption());
    onClose();
  };

  const handleCopyUrl = async (id: string, url: string) => {
    try {
      await navigator.clipboard.writeText(url);
      setCopiedUrlId(id);
      setInternetUrl(url);
      onNotify('Copied 3D model URL to clipboard & pasted into importer.');
      window.setTimeout(() => setCopiedUrlId(null), 1800);
    } catch {
      setInternetUrl(url);
      onNotify('Pasted 3D model URL into importer.');
    }
  };

  const handleExtractFromVideo = async () => {
    if (!videoFile && !videoHint.trim()) {
      onNotify('Upload a video clip (or enter a video scene prompt) to extract 3D assets.');
      return;
    }
    setIsExtractingVideo(true);
    setVideoSummary(null);
    try {
      let resp: Response;
      if (videoFile) {
        const frames = await sampleVideoFramesClientSide(videoFile, 3);
        if (frames.length > 0) {
          resp = await fetch('/api/ai/extract-video-assets', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ frames, hint: videoHint.trim() }),
          });
        } else {
          const fd = new FormData();
          fd.append('file', videoFile);
          if (videoHint.trim()) fd.append('hint', videoHint.trim());
          resp = await fetch('/api/ai/extract-video-assets', { method: 'POST', body: fd });
        }
      } else {
        // Allow quick extraction preview when user describes a video reference without file
        resp = await fetch('/api/ai/forge-3d-asset', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ prompt: videoHint.trim() }),
        });
        const single = (await resp.json().catch(() => ({}))) as {
          blueprint?: ProceduralAssetBlueprint;
        };
        if (single.blueprint) {
          const bp = normalizeProceduralBlueprint(single.blueprint, 'video_extract');
          setExtractedAssets([bp]);
          setVideoSummary(`Extracted 1 3D asset blueprint from video hint.`);
        }
        return;
      }

      const data = (await resp.json().catch(() => ({}))) as {
        sceneSummary?: string;
        assets?: ProceduralAssetBlueprint[];
        error?: string;
      };
      if (!resp.ok || !Array.isArray(data.assets) || data.assets.length === 0) {
        onNotify(data.error || 'No 3D assets could be extracted from that video.');
        return;
      }
      const cleanList = data.assets.map((a) => normalizeProceduralBlueprint(a, 'video_extract'));
      setExtractedAssets(cleanList);
      setVideoSummary(data.sceneSummary || `Extracted ${cleanList.length} 3D assets from video.`);
      onNotify(`Extracted ${cleanList.length} spawnable 3D assets from video!`);
    } catch (err) {
      onNotify(err instanceof Error ? err.message : 'Video asset extraction failed.');
    } finally {
      setIsExtractingVideo(false);
    }
  };

  const addBlueprintPart = () => {
    setActiveBlueprint((prev) => ({
      ...prev,
      parts: [
        ...prev.parts,
        {
          id: `part-${Date.now().toString(36)}`,
          label: `Part ${prev.parts.length + 1}`,
          shape: 'box',
          position: [0, 0.35 + prev.parts.length * 0.12, 0],
          rotation: [0, 0, 0],
          scale: [0.3, 0.3, 0.3],
          colorHex: '#38BDF8',
          roughness: 0.4,
          metalness: 0.3,
        },
      ],
    }));
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="3D Asset Forge, Internet Importer & Video Extractor"
      data-testid="asset-forge-modal"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4"
    >
      <div className="flex w-full max-w-4xl flex-col overflow-hidden rounded-xl border border-[#252B37] bg-[#11151E] text-[#F3F4F6] shadow-2xl max-h-[88vh]">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-[#252B37] bg-[#0E1117] px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500/20 border border-cyan-400/40 text-cyan-300">
              <Hammer className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-white">
                3D Asset Forge · Internet Copy · Video Extractor
              </h2>
              <p className="text-[11px] text-[#9AA3B5]">
                Create custom Roblox 3D props, copy .GLB models from any HTTPS URL, or extract 3D assets from video clips
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close 3D Asset Forge"
            className="rounded-md p-1.5 text-[#9AA3B5] hover:bg-[#1B212E] hover:text-white cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Mode Tabs + Optional Hand Attachment Selector */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1E2430] bg-[#0C0F16] px-5 py-2.5">
          <div role="tablist" aria-label="3D Asset Forge modes" className="flex items-center gap-1.5">
            {[
              { id: 'create' as const, label: 'Create / Forge 3D', icon: Hammer },
              { id: 'internet' as const, label: 'Copy from Internet URL', icon: Globe },
              { id: 'video' as const, label: 'Extract from Video', icon: Film },
            ].map((t) => {
              const Icon = t.icon;
              const active = activeTab === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  data-testid={`forge-tab-${t.id}`}
                  onClick={() => setActiveTab(t.id)}
                  className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium cursor-pointer transition-colors ${
                    active
                      ? 'bg-cyan-500/20 text-cyan-200 border border-cyan-400/50'
                      : 'text-[#9AA3B5] hover:bg-[#171C27] hover:text-white border border-transparent'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  <span>{t.label}</span>
                </button>
              );
            })}
          </div>

          {charactersInScene.length > 0 && (
            <label className="inline-flex items-center gap-1.5 text-[11px] text-[#9AA3B5]">
              <Hand className="h-3.5 w-3.5 text-amber-400" />
              <span>Spawn Target:</span>
              <select
                aria-label="Spawn target world or character hand"
                value={attachSelection}
                onChange={(e) => setAttachSelection(e.target.value)}
                className="rounded border border-[#2A3142] bg-[#141821] px-2 py-1 text-[11px] text-white"
              >
                <option value="">Place on 3D Stage Floor</option>
                {charactersInScene.map((ch) => (
                  <React.Fragment key={ch.id}>
                    <option value={`${ch.id}|right`}>Hold in {ch.name} (Right Hand)</option>
                    <option value={`${ch.id}|left`}>Hold in {ch.name} (Left Hand)</option>
                  </React.Fragment>
                ))}
              </select>
            </label>
          )}
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-5">
          {activeTab === 'create' && (
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
              {/* Left: AI Prompt Forge + Starter Blueprints */}
              <div className="space-y-4 lg:col-span-5">
                <div className="rounded-lg border border-[#252B37] bg-[#0B0D12] p-3.5 space-y-2.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-cyan-300">
                    AI Prompt-to-3D Forge
                  </div>
                  <div className="flex gap-1.5">
                    <input
                      type="text"
                      aria-label="Describe a 3D asset to forge"
                      data-testid="forge-prompt-input"
                      value={forgePrompt}
                      onChange={(e) => setForgePrompt(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') void handleForgeWithAi();
                      }}
                      placeholder="e.g. Glowing frost katana, sci-fi radar..."
                      className="flex-1 rounded-md border border-[#2A3142] bg-[#141821] px-2.5 py-1.5 text-xs text-white placeholder:text-slate-500"
                    />
                    <button
                      type="button"
                      data-testid="forge-ai-generate-btn"
                      disabled={isForgingAi}
                      onClick={() => void handleForgeWithAi()}
                      className="inline-flex items-center gap-1 rounded-md bg-amber-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-amber-400 disabled:opacity-50 cursor-pointer"
                    >
                      {isForgingAi ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Sparkles className="h-3.5 w-3.5" />
                      )}
                      <span>Forge</span>
                    </button>
                  </div>
                </div>

                <div className="space-y-2">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-[#9AA3B5]">
                    Starter &amp; Saved 3D Blueprints
                  </div>
                  <div className="space-y-1.5 max-h-72 overflow-y-auto pr-1">
                    {[...savedBlueprints, ...FORGE_STARTER_BLUEPRINTS].map((bp) => {
                      const selected = activeBlueprint.id === bp.id;
                      return (
                        <button
                          key={bp.id}
                          type="button"
                          onClick={() => setActiveBlueprint(structuredClone(bp))}
                          className={`flex w-full items-center justify-between rounded-lg border px-3 py-2 text-left transition-colors cursor-pointer ${
                            selected
                              ? 'border-cyan-400/70 bg-cyan-500/12 text-white'
                              : 'border-[#222836] bg-[#0B0D12] text-slate-200 hover:border-slate-600'
                          }`}
                        >
                          <div className="min-w-0">
                            <div className="truncate text-xs font-semibold">{bp.name}</div>
                            <div className="text-[10px] text-[#9AA3B5]">
                              {bp.category} · {bp.parts.length} PBR parts
                            </div>
                          </div>
                          <div className="flex items-center gap-1 shrink-0">
                            {bp.parts.slice(0, 3).map((p) => (
                              <span
                                key={p.id}
                                className="h-3 w-3 rounded-sm border border-white/20"
                                style={{ backgroundColor: p.colorHex }}
                              />
                            ))}
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>

              {/* Right: Live Parametric Part Editor */}
              <div className="space-y-3 lg:col-span-7">
                <div className="rounded-lg border border-[#252B37] bg-[#0B0D12] p-3.5 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <input
                      type="text"
                      aria-label="Blueprint name"
                      value={activeBlueprint.name}
                      onChange={(e) =>
                        setActiveBlueprint((prev) => ({ ...prev, name: e.target.value }))
                      }
                      className="rounded border border-[#2A3142] bg-[#141821] px-2.5 py-1 text-xs font-semibold text-white"
                    />
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={addBlueprintPart}
                        className="inline-flex items-center gap-1 rounded border border-[#2A3142] bg-[#141821] px-2 py-1 text-[11px] text-cyan-200 hover:border-cyan-400 cursor-pointer"
                      >
                        <Plus className="h-3 w-3" />
                        Add Part
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          onSaveBlueprint(activeBlueprint);
                          onNotify(`Saved "${activeBlueprint.name}" to your 3D Forge Vault.`);
                        }}
                        className="rounded border border-[#2A3142] bg-[#141821] px-2.5 py-1 text-[11px] text-slate-200 hover:border-amber-400 cursor-pointer"
                      >
                        Save Preset
                      </button>
                    </div>
                  </div>

                  <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                    {activeBlueprint.parts.map((part, idx) => (
                      <div
                        key={part.id}
                        className="grid grid-cols-12 items-center gap-1.5 rounded-md border border-[#1E2430] bg-[#11151E] p-2 text-[11px]"
                      >
                        <input
                          type="text"
                          aria-label={`Part ${idx + 1} label`}
                          value={part.label}
                          onChange={(e) => {
                            const val = e.target.value;
                            setActiveBlueprint((prev) => ({
                              ...prev,
                              parts: prev.parts.map((p, i) =>
                                i === idx ? { ...p, label: val } : p
                              ),
                            }));
                          }}
                          className="col-span-3 rounded border border-[#252B37] bg-[#0B0D12] px-1.5 py-1 text-[11px] text-white"
                        />
                        <select
                          aria-label={`Part ${idx + 1} shape`}
                          value={part.shape}
                          onChange={(e) => {
                            const shape = e.target.value as ProceduralPartShape;
                            setActiveBlueprint((prev) => ({
                              ...prev,
                              parts: prev.parts.map((p, i) => (i === idx ? { ...p, shape } : p)),
                            }));
                          }}
                          className="col-span-3 rounded border border-[#252B37] bg-[#0B0D12] px-1.5 py-1 text-[11px] text-slate-200"
                        >
                          {SHAPE_OPTIONS.map((sh) => (
                            <option key={sh} value={sh}>
                              {sh}
                            </option>
                          ))}
                        </select>
                        <input
                          type="color"
                          aria-label={`Part ${idx + 1} color`}
                          value={part.colorHex}
                          onChange={(e) => {
                            const colorHex = e.target.value.toUpperCase();
                            setActiveBlueprint((prev) => ({
                              ...prev,
                              parts: prev.parts.map((p, i) =>
                                i === idx
                                  ? {
                                      ...p,
                                      colorHex,
                                      ...(p.emissiveIntensity ? { emissiveHex: colorHex } : {}),
                                    }
                                  : p
                              ),
                            }));
                          }}
                          className="col-span-2 h-6 w-full cursor-pointer rounded border border-[#252B37] bg-[#0B0D12]"
                        />
                        <label className="col-span-3 inline-flex items-center gap-1 text-[10px] text-[#9AA3B5] cursor-pointer">
                          <input
                            type="checkbox"
                            checked={(part.emissiveIntensity ?? 0) > 0}
                            onChange={(e) => {
                              const glow = e.target.checked;
                              setActiveBlueprint((prev) => ({
                                ...prev,
                                parts: prev.parts.map((p, i) =>
                                  i === idx
                                    ? {
                                        ...p,
                                        emissiveHex: glow ? p.colorHex : undefined,
                                        emissiveIntensity: glow ? 1.8 : 0,
                                      }
                                    : p
                                ),
                              }));
                            }}
                            className="accent-amber-500"
                          />
                          <span>Glow</span>
                        </label>
                        <button
                          type="button"
                          disabled={activeBlueprint.parts.length <= 1}
                          onClick={() =>
                            setActiveBlueprint((prev) => ({
                              ...prev,
                              parts: prev.parts.filter((_, i) => i !== idx),
                            }))
                          }
                          aria-label={`Remove ${part.label}`}
                          className="col-span-1 flex justify-center rounded p-1 text-slate-400 hover:bg-rose-500/20 hover:text-rose-300 disabled:opacity-30 cursor-pointer"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    ))}
                  </div>

                  <div className="flex items-center justify-end gap-2 pt-2 border-t border-[#1E2430]">
                    <button
                      type="button"
                      data-testid="forge-spawn-btn"
                      onClick={() => {
                        onSpawnProceduralAsset(activeBlueprint, parseAttachOption());
                        onClose();
                      }}
                      className="inline-flex items-center gap-1.5 rounded-md bg-amber-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-amber-400 cursor-pointer"
                    >
                      <Hammer className="h-3.5 w-3.5" />
                      <span>
                        {attachSelection ? 'Spawn & Attach to Hand' : 'Spawn on 3D Stage'}
                      </span>
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'internet' && (
            <div className="space-y-4">
              <div className="rounded-lg border border-[#252B37] bg-[#0B0D12] p-4 space-y-3">
                <div className="text-xs font-semibold text-white">
                  Paste Any Public HTTPS 3D Model URL (.glb / .gltf)
                </div>
                <p className="text-[11px] text-[#9AA3B5]">
                  Copy a direct `.glb` or `.gltf` link from GitHub, Polyhaven, Khronos, or any public CDN — BloxForge securely proxies it into your 3D stage with zero CORS issues.
                </p>
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-12">
                  <input
                    type="url"
                    aria-label="External HTTPS 3D model URL"
                    data-testid="internet-asset-url-input"
                    value={internetUrl}
                    onChange={(e) => {
                      setInternetUrl(e.target.value);
                      setUrlError(null);
                    }}
                    placeholder="https://raw.githubusercontent.com/.../model.glb"
                    className="sm:col-span-7 rounded-md border border-[#2A3142] bg-[#141821] px-3 py-2 text-xs text-white placeholder:text-slate-500"
                  />
                  <input
                    type="text"
                    aria-label="Asset display name"
                    value={internetName}
                    onChange={(e) => setInternetName(e.target.value)}
                    placeholder="Optional label"
                    className="sm:col-span-3 rounded-md border border-[#2A3142] bg-[#141821] px-2.5 py-2 text-xs text-white placeholder:text-slate-500"
                  />
                  <button
                    type="button"
                    data-testid="internet-asset-import-btn"
                    onClick={() => handleImportInternetUrl()}
                    className="sm:col-span-2 inline-flex items-center justify-center gap-1.5 rounded-md bg-amber-500 px-3 py-2 text-xs font-semibold text-slate-950 hover:bg-amber-400 cursor-pointer"
                  >
                    <Globe className="h-3.5 w-3.5" />
                    <span>Import</span>
                  </button>
                </div>
                {urlError && (
                  <div
                    role="alert"
                    data-testid="internet-asset-url-error"
                    className="text-xs text-rose-400"
                  >
                    {urlError}
                  </div>
                )}
              </div>

              <div className="space-y-2">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#9AA3B5]">
                  Curated Public Internet 3D Models (1-Click Copy or Import)
                </div>
                <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                  {CURATED_INTERNET_3D_ASSETS.map((item) => (
                    <div
                      key={item.id}
                      className="flex flex-col justify-between gap-2 rounded-lg border border-[#252B37] bg-[#0B0D12] p-3"
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold text-white">{item.name}</span>
                          <span className="rounded bg-[#171C27] px-1.5 py-0.5 text-[10px] text-cyan-300">
                            {item.license}
                          </span>
                        </div>
                        <p className="mt-1 text-[11px] text-[#9AA3B5]">{item.description}</p>
                      </div>
                      <div className="flex items-center gap-2 pt-1">
                        <button
                          type="button"
                          onClick={() => void handleCopyUrl(item.id, item.url)}
                          className="inline-flex flex-1 items-center justify-center gap-1 rounded border border-[#2A3142] bg-[#141821] px-2.5 py-1.5 text-[11px] font-medium text-slate-200 hover:border-cyan-400 cursor-pointer"
                        >
                          {copiedUrlId === item.id ? (
                            <Check className="h-3 w-3 text-emerald-400" />
                          ) : (
                            <Copy className="h-3 w-3" />
                          )}
                          <span>{copiedUrlId === item.id ? 'Copied!' : 'Copy URL'}</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleImportInternetUrl(item.url, item.name)}
                          className="inline-flex flex-1 items-center justify-center gap-1 rounded bg-amber-500 px-2.5 py-1.5 text-[11px] font-semibold text-slate-950 hover:bg-amber-400 cursor-pointer"
                        >
                          <span>Import to 3D</span>
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'video' && (
            <div className="space-y-4">
              <div className="rounded-lg border border-[#252B37] bg-[#0B0D12] p-4 space-y-3">
                <div className="text-xs font-semibold text-white">
                  Extract Reusable 3D Assets from Any Video Clip
                </div>
                <p className="text-[11px] text-[#9AA3B5]">
                  Upload a viral Short or gameplay clip (.mp4 / .webm / .mov) — BloxForge samples keyframes and converts visible props, weapons, and gadgets into spawnable 3D Roblox blueprints.
                </p>
                <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-12">
                  <div className="sm:col-span-5">
                    <input
                      ref={videoInputRef}
                      type="file"
                      accept="video/mp4,video/webm,video/quicktime"
                      className="hidden"
                      onChange={(e) => setVideoFile(e.target.files?.[0] ?? null)}
                    />
                    <button
                      type="button"
                      onClick={() => videoInputRef.current?.click()}
                      className="flex w-full items-center justify-center gap-2 rounded-md border border-dashed border-[#343E52] bg-[#141821] px-3 py-2 text-xs text-slate-200 hover:border-cyan-400 cursor-pointer"
                    >
                      <Upload className="h-3.5 w-3.5 text-cyan-400" />
                      <span className="truncate">
                        {videoFile ? videoFile.name : 'Choose Video Clip (.mp4 / .webm)'}
                      </span>
                    </button>
                  </div>
                  <input
                    type="text"
                    aria-label="What props to extract from video"
                    data-testid="video-extract-hint-input"
                    value={videoHint}
                    onChange={(e) => setVideoHint(e.target.value)}
                    placeholder="Focus hint (e.g. glowing lantern, sword, drone)"
                    className="sm:col-span-5 rounded-md border border-[#2A3142] bg-[#141821] px-3 py-2 text-xs text-white placeholder:text-slate-500"
                  />
                  <button
                    type="button"
                    data-testid="video-extract-run-btn"
                    disabled={isExtractingVideo}
                    onClick={() => void handleExtractFromVideo()}
                    className="sm:col-span-2 inline-flex items-center justify-center gap-1.5 rounded-md bg-amber-500 px-3 py-2 text-xs font-semibold text-slate-950 hover:bg-amber-400 disabled:opacity-50 cursor-pointer"
                  >
                    {isExtractingVideo ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <Sparkles className="h-3.5 w-3.5" />
                    )}
                    <span>{isExtractingVideo ? 'Scanning…' : 'Extract'}</span>
                  </button>
                </div>
              </div>

              {videoSummary && (
                <div className="rounded-md border border-emerald-500/35 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-200">
                  {videoSummary}
                </div>
              )}

              {extractedAssets.length > 0 && (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {extractedAssets.map((bp) => (
                    <div
                      key={bp.id}
                      className="flex flex-col justify-between gap-2.5 rounded-lg border border-[#252B37] bg-[#0B0D12] p-3.5"
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold text-white">{bp.name}</span>
                          <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] text-cyan-300">
                            {bp.category} · {bp.parts.length} parts
                          </span>
                        </div>
                        <p className="mt-1 text-[11px] text-[#9AA3B5]">{bp.description}</p>
                        <div className="mt-2 flex items-center gap-1.5">
                          {bp.parts.slice(0, 6).map((p) => (
                            <span
                              key={p.id}
                              title={`${p.label} (${p.shape})`}
                              className="h-3.5 w-3.5 rounded border border-white/20"
                              style={{ backgroundColor: p.colorHex }}
                            />
                          ))}
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => {
                            onSaveBlueprint(bp);
                            onNotify(`Saved "${bp.name}" to your 3D Forge presets.`);
                          }}
                          className="rounded border border-[#2A3142] bg-[#141821] px-2.5 py-1.5 text-[11px] text-slate-200 hover:border-amber-400 cursor-pointer"
                        >
                          Save
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            onSpawnProceduralAsset(bp, parseAttachOption());
                            onClose();
                          }}
                          className="flex-1 rounded bg-amber-500 px-3 py-1.5 text-[11px] font-semibold text-slate-950 hover:bg-amber-400 cursor-pointer"
                        >
                          {attachSelection ? 'Spawn & Hold in Hand' : 'Spawn in 3D Stage'}
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
