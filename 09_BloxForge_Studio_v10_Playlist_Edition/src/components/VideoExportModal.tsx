import React, { useMemo, useRef, useState } from 'react';
import {
  CheckCircle2,
  Copy,
  Download,
  FileText,
  Film,
  FolderArchive,
  Image as ImageIcon,
  Play,
  Sliders,
  Sparkles,
  Square,
  Volume2,
  X,
} from 'lucide-react';
import type {
  AudioTrackLaneId,
  EnvironmentDioramaId,
  TimelineFps,
  TimelineProject,
} from '../types/studio';
import type { LoadedAudioTrackData } from '../utils/audioLipSyncEngine';
import {
  generateShortsMetadataPack,
  generateSrtFromCaptions,
  generateVttFromCaptions,
} from '../utils/exportExtrasLogic';
import { evaluateCaptionAtTime } from '../utils/timelineEngine';
import {
  ASPECT_RATIO_PRESETS,
  buildZipArchive,
  computeDeterministicFrameTimestamps,
  computeSuggestedExportEndSec,
  createTimelineExportAudioMix,
  drawBurnInCaptionsToCanvas,
  EXPORT_RESOLUTIONS,
  generateFfmpegMuxCommand,
  pickBestVideoMimeType,
  type AspectRatioPreset,
  type ExportResolutionId,
  type VideoExportMode,
  type ZipFileEntry,
} from '../utils/videoExportEngine';

export interface DeterministicFrameRenderRequest {
  timeSec: number;
  dtSec: number;
  width: number;
  height: number;
  targetCanvas: HTMLCanvasElement;
  burnInCaptions: boolean;
}

interface VideoExportModalProps {
  timeline: TimelineProject;
  loadedAudioTracks?: Partial<Record<AudioTrackLaneId, LoadedAudioTrackData>>;
  aspectPreset: AspectRatioPreset;
  dioramaId?: EnvironmentDioramaId;
  episodeTitle?: string;
  channelHandle?: string;
  burnInCaptions: boolean;
  onChangeBurnInCaptions: (next: boolean) => void;
  onOpenThumbnailMaker?: () => void;
  onBeginExportSession: (width: number, height: number) => boolean;
  onRenderFrameAtTime: (req: DeterministicFrameRenderRequest) => void;
  onEndExportSession: () => void;
  onClose: () => void;
  onNotify: (msg: string) => void;
}

export const VideoExportModal: React.FC<VideoExportModalProps> = ({
  timeline,
  loadedAudioTracks,
  aspectPreset,
  dioramaId = 'wet_alley',
  episodeTitle = 'Roblox 3D Story Short',
  channelHandle,
  burnInCaptions,
  onChangeBurnInCaptions,
  onOpenThumbnailMaker,
  onBeginExportSession,
  onRenderFrameAtTime,
  onEndExportSession,
  onClose,
  onNotify,
}) => {
  const defaultRes = ASPECT_RATIO_PRESETS[aspectPreset].defaultResolution;
  const suggestedEnd = useMemo(() => computeSuggestedExportEndSec(timeline), [timeline]);

  const [mode, setMode] = useState<VideoExportMode>('realtime_webm');
  const [resolutionId, setResolutionId] = useState<ExportResolutionId>(defaultRes);
  const [fps, setFps] = useState<TimelineFps>(timeline.fps);
  const [startSec, setStartSec] = useState<number>(0);
  const [endSec, setEndSec] = useState<number>(suggestedEnd);
  const [bitrateMbps, setBitrateMbps] = useState<number>(12);
  const [includeAudioMix, setIncludeAudioMix] = useState<boolean>(true);

  const [isExporting, setIsExporting] = useState<boolean>(false);
  const [progressPct, setProgressPct] = useState<number>(0);
  const [statusLabel, setStatusLabel] = useState<string>('');
  const [frameStatus, setFrameStatus] = useState<string>('');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [lastDownloadUrl, setLastDownloadUrl] = useState<string | null>(null);
  const [lastDownloadName, setLastDownloadName] = useState<string>('');
  const [ffmpegPreview, setFfmpegPreview] = useState<string | null>(null);

  const cancelRef = useRef<boolean>(false);

  const resSpec = EXPORT_RESOLUTIONS[resolutionId];
  const safeSpan = Math.max(0.25, endSec - startSec);
  const estimatedFrames = Math.max(1, Math.round(safeSpan * fps));

  const triggerDownload = (blob: Blob, filename: string) => {
    if (lastDownloadUrl) {
      URL.revokeObjectURL(lastDownloadUrl);
    }
    const url = URL.createObjectURL(blob);
    setLastDownloadUrl(url);
    setLastDownloadName(filename);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
  };

  const handleStartExport = async () => {
    setErrorMessage(null);
    setFfmpegPreview(null);
    cancelRef.current = false;

    const { width, height } = resSpec;
    if (!onBeginExportSession(width, height)) {
      setErrorMessage('3D WebGL stage is not ready for export.');
      return;
    }

    setIsExporting(true);
    setProgressPct(0);

    const compositeCanvas = document.createElement('canvas');
    compositeCanvas.width = width;
    compositeCanvas.height = height;
    const ctx2d = compositeCanvas.getContext('2d');

    try {
      if (mode === 'realtime_webm') {
        if (typeof MediaRecorder === 'undefined') {
          throw new Error('MediaRecorder is not supported in this browser.');
        }

        const mimeType = pickBestVideoMimeType();
        const videoStream = compositeCanvas.captureStream(fps);
        const audioMix = includeAudioMix
          ? createTimelineExportAudioMix(timeline, startSec, endSec, loadedAudioTracks)
          : null;

        const combinedStream = new MediaStream([
          ...videoStream.getVideoTracks(),
          ...(audioMix ? audioMix.stream.getAudioTracks() : []),
        ]);

        const chunks: BlobPart[] = [];
        const recorder = new MediaRecorder(combinedStream, {
          mimeType,
          videoBitsPerSecond: bitrateMbps * 1_000_000,
        });
        recorder.ondataavailable = (ev) => {
          if (ev.data && ev.data.size > 0) chunks.push(ev.data);
        };

        const stoppedPromise = new Promise<Blob>((resolve) => {
          recorder.onstop = () => {
            resolve(new Blob(chunks, { type: mimeType }));
          };
        });

        setStatusLabel(`Recording real-time ${width}×${height} @ ${fps} FPS (${bitrateMbps} Mbps)…`);
        recorder.start(250);

        const wallStart = performance.now();
        let prevElapsed = 0;
        let renderedCount = 0;

        while (!cancelRef.current) {
          const elapsedSec = (performance.now() - wallStart) / 1000;
          const currentT = Math.min(endSec, startSec + elapsedSec);
          const dtSec = Math.max(0.004, Math.min(0.05, elapsedSec - prevElapsed));
          prevElapsed = elapsedSec;

          onRenderFrameAtTime({
            timeSec: currentT,
            dtSec,
            width,
            height,
            targetCanvas: compositeCanvas,
            burnInCaptions,
          });

          if (burnInCaptions && ctx2d) {
            const cue = evaluateCaptionAtTime(
              timeline.captionCues,
              currentT,
              timeline.deadSilenceZones
            );
            drawBurnInCaptionsToCanvas(ctx2d, width, height, cue, currentT);
          }

          renderedCount++;
          const pct = Math.min(100, Math.round(((currentT - startSec) / safeSpan) * 100));
          setProgressPct(pct);
          setFrameStatus(
            `${currentT.toFixed(2)}s / ${endSec.toFixed(2)}s · ${renderedCount} frames captured`
          );

          if (currentT >= endSec) break;
          await new Promise<void>((r) => requestAnimationFrame(() => r()));
        }

        recorder.stop();
        audioMix?.stop();
        const blob = await stoppedPromise;

        if (!cancelRef.current) {
          const filename = `bloxforge_${width}x${height}_${fps}fps_realtime.webm`;
          triggerDownload(blob, filename);
          setProgressPct(100);
          setStatusLabel(`Exported ${filename} (${(blob.size / (1024 * 1024)).toFixed(2)} MB)`);
          onNotify(`Downloaded ${filename}.`);
        } else {
          setStatusLabel('Export cancelled.');
        }
      } else if (mode === 'deterministic_webm') {
        if (typeof MediaRecorder === 'undefined') {
          throw new Error('MediaRecorder is not supported in this browser.');
        }

        const timestamps = computeDeterministicFrameTimestamps(startSec, endSec, fps);
        const dtSec = 1 / fps;
        const mimeType = pickBestVideoMimeType();

        // Capture stream with 0 auto-FPS so we push frames deterministically via requestFrame()
        const stream = compositeCanvas.captureStream(0);
        const track = stream.getVideoTracks()[0] as MediaStreamTrack & {
          requestFrame?: () => void;
        };

        const chunks: BlobPart[] = [];
        const recorder = new MediaRecorder(stream, {
          mimeType,
          videoBitsPerSecond: bitrateMbps * 1_000_000,
        });
        recorder.ondataavailable = (ev) => {
          if (ev.data && ev.data.size > 0) chunks.push(ev.data);
        };
        const stoppedPromise = new Promise<Blob>((resolve) => {
          recorder.onstop = () => resolve(new Blob(chunks, { type: mimeType }));
        });

        setStatusLabel(
          `Stepping ${timestamps.length} deterministic frames (${width}×${height} @ ${fps} FPS)…`
        );
        recorder.start(250);

        const framePaceMs = Math.max(8, Math.round(1000 / fps));
        for (let i = 0; i < timestamps.length; i++) {
          if (cancelRef.current) break;
          const t = timestamps[i];
          onRenderFrameAtTime({
            timeSec: t,
            dtSec,
            width,
            height,
            targetCanvas: compositeCanvas,
            burnInCaptions,
          });
          if (burnInCaptions && ctx2d) {
            const cue = evaluateCaptionAtTime(
              timeline.captionCues,
              t,
              timeline.deadSilenceZones
            );
            drawBurnInCaptionsToCanvas(ctx2d, width, height, cue, t);
          }

          track?.requestFrame?.();

          setProgressPct(Math.round(((i + 1) / timestamps.length) * 100));
          setFrameStatus(`Frame ${i + 1} / ${timestamps.length} · ${t.toFixed(2)}s`);
          // Brief yield so MediaRecorder encodes each frame timestamp cleanly without freezing UI
          await new Promise<void>((r) => window.setTimeout(r, framePaceMs));
        }

        recorder.stop();
        const blob = await stoppedPromise;

        if (!cancelRef.current) {
          const filename = `bloxforge_${width}x${height}_${fps}fps_hq.webm`;
          triggerDownload(blob, filename);
          setProgressPct(100);
          setStatusLabel(`Exported ${filename} (${(blob.size / (1024 * 1024)).toFixed(2)} MB)`);
          onNotify(`Downloaded deterministic HQ WebM (${timestamps.length} frames).`);
        } else {
          setStatusLabel('Export cancelled.');
        }
      } else {
        // Deterministic Lossless PNG Sequence ZIP + ffmpeg_mux_command.txt
        const timestamps = computeDeterministicFrameTimestamps(startSec, endSec, fps);
        const dtSec = 1 / fps;
        const zipEntries: ZipFileEntry[] = [];

        setStatusLabel(
          `Rendering ${timestamps.length} lossless PNG frames (${width}×${height})…`
        );

        for (let i = 0; i < timestamps.length; i++) {
          if (cancelRef.current) break;
          const t = timestamps[i];
          onRenderFrameAtTime({
            timeSec: t,
            dtSec,
            width,
            height,
            targetCanvas: compositeCanvas,
            burnInCaptions,
          });
          if (burnInCaptions && ctx2d) {
            const cue = evaluateCaptionAtTime(
              timeline.captionCues,
              t,
              timeline.deadSilenceZones
            );
            drawBurnInCaptionsToCanvas(ctx2d, width, height, cue, t);
          }

          const pngBlob = await new Promise<Blob | null>((resolve) =>
            compositeCanvas.toBlob(resolve, 'image/png')
          );
          if (pngBlob) {
            const buf = new Uint8Array(await pngBlob.arrayBuffer());
            const num = String(i + 1).padStart(5, '0');
            zipEntries.push({ name: `frame_${num}.png`, data: buf });
          }

          setProgressPct(Math.round(((i + 1) / timestamps.length) * 96));
          setFrameStatus(`PNG ${i + 1} / ${timestamps.length} · ${t.toFixed(2)}s`);
          // Yield every frame so progress & Cancel stay responsive
          await new Promise<void>((r) => window.setTimeout(r, 0));
        }

        if (!cancelRef.current) {
          const ffmpegCmd = generateFfmpegMuxCommand({ fps, width, height });
          zipEntries.push({
            name: 'ffmpeg_mux_command.txt',
            data: new TextEncoder().encode(ffmpegCmd),
          });
          setStatusLabel('Packaging lossless PNG sequence .zip archive…');
          const zipBytes = buildZipArchive(zipEntries);
          const zipBlob = new Blob([zipBytes.buffer as ArrayBuffer], {
            type: 'application/zip',
          });
          const filename = `bloxforge_${width}x${height}_${fps}fps_png_sequence.zip`;
          triggerDownload(zipBlob, filename);
          setFfmpegPreview(ffmpegCmd);
          setProgressPct(100);
          setStatusLabel(
            `Exported ${timestamps.length} PNGs + ffmpeg_mux_command.txt (${(zipBlob.size / (1024 * 1024)).toFixed(2)} MB)`
          );
          onNotify(`Downloaded ${filename} (${timestamps.length} lossless PNG frames).`);
        } else {
          setStatusLabel('Export cancelled.');
        }
      }
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : 'Video export failed.');
    } finally {
      onEndExportSession();
      setIsExporting(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Export Animated Video"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4"
    >
      <div className="flex w-full max-w-2xl flex-col overflow-hidden rounded-xl border border-[#252B37] bg-[#11151E] text-[#F3F4F6] shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-[#252B37] bg-[#0E1117] px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-7 w-7 items-center justify-center rounded-md bg-[#F59E0B] text-[#0B0D12]">
              <Film className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-[#F3F4F6]">Export Animated Video</h2>
              <p className="text-[11px] text-[#9AA3B5]">
                Render clean cinema frames directly from the 3D WebGL stage with zero gizmos
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            disabled={isExporting}
            aria-label="Close video export modal"
            className="rounded-md p-1.5 text-[#9AA3B5] hover:bg-[#1B212E] hover:text-white disabled:opacity-40 cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Body */}
        <div className="space-y-4 overflow-y-auto p-5 max-h-[75vh]">
          {/* Export Mode Selector */}
          <div>
            <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[#9AA3B5]">
              Export Engine Mode
            </div>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
              {[
                {
                  id: 'realtime_webm' as const,
                  title: 'Fast Real-Time .WebM',
                  desc: 'VP9/H.264 8–16 Mbps + optional timeline audio mix',
                  icon: Play,
                },
                {
                  id: 'deterministic_webm' as const,
                  title: 'Deterministic HQ .WebM',
                  desc: 'Exact 1/fps frame stepping — zero dropped frames',
                  icon: Sparkles,
                },
                {
                  id: 'png_sequence_zip' as const,
                  title: 'Lossless PNGs (.ZIP)',
                  desc: 'PNG frames + ffmpeg_mux_command.txt for 60fps MP4',
                  icon: FolderArchive,
                },
              ].map((opt) => {
                const Icon = opt.icon;
                const active = mode === opt.id;
                return (
                  <button
                    key={opt.id}
                    type="button"
                    disabled={isExporting}
                    onClick={() => setMode(opt.id)}
                    className={`flex flex-col items-start rounded-lg border p-3 text-left transition-colors cursor-pointer disabled:opacity-50 ${
                      active
                        ? 'border-[#F59E0B] bg-[#F59E0B]/12 text-white'
                        : 'border-[#252B37] bg-[#0B0D12] text-[#D1D5DB] hover:border-[#3A4356]'
                    }`}
                  >
                    <div className="flex items-center gap-1.5 text-xs font-semibold">
                      <Icon className={`h-3.5 w-3.5 ${active ? 'text-[#F59E0B]' : 'text-[#9AA3B5]'}`} />
                      <span>{opt.title}</span>
                    </div>
                    <p className="mt-1 text-[11px] leading-snug text-[#9AA3B5]">{opt.desc}</p>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Resolution, FPS, Range */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <label className="flex flex-col gap-1 text-xs">
              <span className="font-medium text-[#9AA3B5]">Target Resolution</span>
              <select
                aria-label="Target export resolution"
                disabled={isExporting}
                value={resolutionId}
                onChange={(e) => setResolutionId(e.target.value as ExportResolutionId)}
                className="rounded-md border border-[#252B37] bg-[#0B0D12] px-2.5 py-2 text-xs text-white"
              >
                {(Object.keys(EXPORT_RESOLUTIONS) as ExportResolutionId[]).map((rid) => (
                  <option key={rid} value={rid}>
                    {EXPORT_RESOLUTIONS[rid].label}
                  </option>
                ))}
              </select>
            </label>

            <div className="grid grid-cols-2 gap-2">
              <label className="flex flex-col gap-1 text-xs">
                <span className="font-medium text-[#9AA3B5]">Frame Rate</span>
                <select
                  aria-label="Export frame rate"
                  disabled={isExporting}
                  value={fps}
                  onChange={(e) => setFps(Number(e.target.value) as TimelineFps)}
                  className="rounded-md border border-[#252B37] bg-[#0B0D12] px-2.5 py-2 font-mono text-xs text-white"
                >
                  <option value={24}>24 FPS</option>
                  <option value={30}>30 FPS</option>
                  <option value={60}>60 FPS</option>
                </select>
              </label>

              <div className="flex flex-col justify-between text-xs">
                <span className="font-medium text-[#9AA3B5]">Total Frames</span>
                <div className="rounded-md border border-[#252B37] bg-[#0B0D12] px-2.5 py-2 font-mono text-xs text-[#F59E0B]">
                  {estimatedFrames} frames
                </div>
              </div>
            </div>
          </div>

          {/* Start / End Range + Bitrate */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="flex flex-col gap-1 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-medium text-[#9AA3B5]">Time Range (sec)</span>
                <button
                  type="button"
                  disabled={isExporting}
                  onClick={() => {
                    setStartSec(0);
                    setEndSec(suggestedEnd);
                  }}
                  className="text-[11px] font-medium text-[#F59E0B] hover:underline cursor-pointer"
                >
                  Fit to Story ({suggestedEnd}s)
                </button>
              </div>
              <div className="flex items-center gap-2">
                <input
                  type="number"
                  aria-label="Export start time"
                  disabled={isExporting}
                  min={0}
                  max={Math.max(0, endSec - 0.5)}
                  step={0.5}
                  value={startSec}
                  onChange={(e) => setStartSec(Math.max(0, Number(e.target.value) || 0))}
                  className="w-full rounded-md border border-[#252B37] bg-[#0B0D12] px-2.5 py-1.5 font-mono text-xs text-white"
                />
                <span className="text-[#9CA3AF]">to</span>
                <input
                  type="number"
                  aria-label="Export end time"
                  disabled={isExporting}
                  min={startSec + 0.5}
                  max={timeline.durationSec}
                  step={0.5}
                  value={endSec}
                  onChange={(e) =>
                    setEndSec(
                      Math.min(
                        timeline.durationSec,
                        Math.max(startSec + 0.5, Number(e.target.value) || 1)
                      )
                    )
                  }
                  className="w-full rounded-md border border-[#252B37] bg-[#0B0D12] px-2.5 py-1.5 font-mono text-xs text-white"
                />
              </div>
            </div>

            {mode !== 'png_sequence_zip' ? (
              <label className="flex flex-col gap-1.5 text-xs">
                <span className="flex items-center justify-between font-medium text-[#9AA3B5]">
                  <span className="inline-flex items-center gap-1">
                    <Sliders className="h-3 w-3" />
                    Video Bitrate
                  </span>
                  <span className="font-mono text-white">{bitrateMbps} Mbps</span>
                </span>
                <input
                  type="range"
                  aria-label="Video bitrate in Mbps"
                  disabled={isExporting}
                  min={8}
                  max={16}
                  step={1}
                  value={bitrateMbps}
                  onChange={(e) => setBitrateMbps(Number(e.target.value))}
                  className="mt-1 w-full accent-[#F59E0B] cursor-pointer"
                />
              </label>
            ) : (
              <div className="rounded-lg border border-[#252B37] bg-[#0B0D12] px-3 py-2 text-[11px] text-[#9AA3B5]">
                Outputs lossless PNGs + <span className="font-mono text-white">ffmpeg_mux_command.txt</span> ready for 60fps MP4 encoding.
              </div>
            )}
          </div>

          {/* Compositing Toggles */}
          <div className="flex flex-wrap items-center gap-4 border-y border-[#1F2533] py-3 text-xs">
            <label className="inline-flex items-center gap-2 text-[#E5E7EB] cursor-pointer">
              <input
                type="checkbox"
                disabled={isExporting}
                checked={burnInCaptions}
                onChange={(e) => onChangeBurnInCaptions(e.target.checked)}
                className="accent-[#F59E0B]"
              />
              <span>Burn-In Pop-Word Captions &amp; Chapter Badge</span>
            </label>

            {mode === 'realtime_webm' && (
              <label className="inline-flex items-center gap-2 text-[#E5E7EB] cursor-pointer">
                <input
                  type="checkbox"
                  disabled={isExporting}
                  checked={includeAudioMix}
                  onChange={(e) => setIncludeAudioMix(e.target.checked)}
                  className="accent-[#F59E0B]"
                />
                <Volume2 className="h-3.5 w-3.5 text-[#9AA3B5]" />
                <span>Include Timeline WebAudio Mix (Voiceover + BGM + SFX)</span>
              </label>
            )}
          </div>

          {/* Shorts Packaging: Subtitles (.SRT/.VTT), Viral Metadata & 3D Thumbnail */}
          <div className="rounded-lg border border-[#222836] bg-[#0B0D12] p-3 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#9AA3B5]">
              Shorts Packaging · Subtitles &amp; Cover
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                data-testid="export-srt-btn"
                disabled={isExporting || timeline.captionCues.length === 0}
                onClick={() => {
                  const srt = generateSrtFromCaptions(timeline.captionCues);
                  const blob = new Blob([srt], { type: 'text/plain;charset=utf-8' });
                  triggerDownload(blob, 'bloxforge_subtitles.srt');
                  onNotify(`Downloaded bloxforge_subtitles.srt (${timeline.captionCues.length} cues).`);
                }}
                className="inline-flex items-center gap-1.5 rounded-md border border-[#2A3142] bg-[#141821] px-2.5 py-1.5 text-[11px] font-medium text-slate-200 hover:border-amber-400 disabled:opacity-40 cursor-pointer"
              >
                <FileText className="h-3 w-3 text-amber-400" />
                <span>Download .SRT</span>
              </button>

              <button
                type="button"
                data-testid="export-vtt-btn"
                disabled={isExporting || timeline.captionCues.length === 0}
                onClick={() => {
                  const vtt = generateVttFromCaptions(timeline.captionCues);
                  const blob = new Blob([vtt], { type: 'text/vtt;charset=utf-8' });
                  triggerDownload(blob, 'bloxforge_subtitles.vtt');
                  onNotify(`Downloaded bloxforge_subtitles.vtt (${timeline.captionCues.length} cues).`);
                }}
                className="inline-flex items-center gap-1.5 rounded-md border border-[#2A3142] bg-[#141821] px-2.5 py-1.5 text-[11px] font-medium text-slate-200 hover:border-amber-400 disabled:opacity-40 cursor-pointer"
              >
                <FileText className="h-3 w-3 text-cyan-400" />
                <span>Download .VTT</span>
              </button>

              <button
                type="button"
                data-testid="export-copy-metadata-btn"
                disabled={isExporting}
                onClick={() => {
                  const pack = generateShortsMetadataPack(
                    episodeTitle,
                    timeline,
                    dioramaId,
                    channelHandle
                  );
                  const text = `TITLE:\n${pack.suggestedTitle}\n\nDESCRIPTION:\n${pack.description}\n\nTAGS:\n${pack.tagsCsv}`;
                  void navigator.clipboard
                    ?.writeText(text)
                    .then(() => onNotify('Copied YouTube Shorts title, chapters, hashtags & tags!'))
                    .catch(() => onNotify('Generated Shorts metadata pack.'));
                }}
                className="inline-flex items-center gap-1.5 rounded-md border border-[#2A3142] bg-[#141821] px-2.5 py-1.5 text-[11px] font-medium text-slate-200 hover:border-emerald-400 cursor-pointer"
              >
                <Copy className="h-3 w-3 text-emerald-400" />
                <span>Copy Shorts Metadata</span>
              </button>

              {onOpenThumbnailMaker && (
                <button
                  type="button"
                  data-testid="export-open-thumbnail-btn"
                  disabled={isExporting}
                  onClick={onOpenThumbnailMaker}
                  className="inline-flex items-center gap-1.5 rounded-md border border-amber-500/45 bg-amber-500/12 px-2.5 py-1.5 text-[11px] font-semibold text-amber-200 hover:bg-amber-500/20 cursor-pointer"
                >
                  <ImageIcon className="h-3 w-3" />
                  <span>3D Viral Thumbnail Maker</span>
                </button>
              )}
            </div>
          </div>

          {/* Progress Bar & Status */}
          {(isExporting || statusLabel || errorMessage) && (
            <div className="rounded-lg border border-[#252B37] bg-[#0B0D12] p-3.5 space-y-2">
              {errorMessage ? (
                <div className="text-xs text-rose-400">{errorMessage}</div>
              ) : (
                <>
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-[#E5E7EB]">{statusLabel}</span>
                    <span className="font-mono font-semibold text-[#F59E0B]">{progressPct}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-[#1C2230]">
                    <div
                      className="h-full bg-[#F59E0B] transition-all duration-100"
                      style={{ width: `${progressPct}%` }}
                    />
                  </div>
                  {frameStatus && (
                    <div className="font-mono text-[11px] text-[#9AA3B5]">{frameStatus}</div>
                  )}
                </>
              )}

              {lastDownloadUrl && !isExporting && (
                <div className="flex items-center justify-between pt-1">
                  <span className="inline-flex items-center gap-1.5 text-xs text-emerald-400">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    <span>Ready: {lastDownloadName}</span>
                  </span>
                  <a
                    href={lastDownloadUrl}
                    download={lastDownloadName}
                    className="inline-flex items-center gap-1 rounded-md border border-[#2A3142] bg-[#161B26] px-2.5 py-1 text-[11px] font-medium text-white hover:border-[#F59E0B]"
                  >
                    <Download className="h-3 w-3" />
                    Download Again
                  </a>
                </div>
              )}

              {ffmpegPreview && !isExporting && (
                <pre className="mt-2 max-h-28 overflow-x-auto rounded border border-[#1E2430] bg-[#07090D] p-2 font-mono text-[10px] text-[#9AA3B5]">
                  {ffmpegPreview}
                </pre>
              )}
            </div>
          )}
        </div>

        {/* Footer Actions */}
        <div className="flex items-center justify-between border-t border-[#252B37] bg-[#0E1117] px-5 py-3">
          <div className="text-[11px] text-[#9AA3B5]">
            Output: <span className="font-mono text-[#E5E7EB]">{resSpec.width}×{resSpec.height}</span> ·{' '}
            <span className="font-mono text-[#E5E7EB]">{fps} FPS</span>
          </div>

          <div className="flex items-center gap-2">
            {isExporting ? (
              <button
                type="button"
                onClick={() => {
                  cancelRef.current = true;
                }}
                className="inline-flex items-center gap-1.5 rounded-md border border-rose-500/40 bg-rose-500/15 px-3.5 py-2 text-xs font-semibold text-rose-300 hover:bg-rose-500/25 cursor-pointer"
              >
                <Square className="h-3.5 w-3.5" />
                Cancel Export
              </button>
            ) : (
              <>
                <button
                  type="button"
                  onClick={onClose}
                  className="rounded-md border border-[#252B37] bg-[#141821] px-3.5 py-2 text-xs font-medium text-[#D1D5DB] hover:text-white cursor-pointer"
                >
                  Close
                </button>
                <button
                  type="button"
                  onClick={() => void handleStartExport()}
                  className="inline-flex items-center gap-1.5 rounded-md bg-[#F59E0B] px-4 py-2 text-xs font-semibold text-[#0B0D12] hover:bg-[#FBBF24] cursor-pointer"
                >
                  <Download className="h-3.5 w-3.5" />
                  {mode === 'png_sequence_zip'
                    ? 'Export PNG Sequence (.ZIP)'
                    : 'Start Video Export (.WebM)'}
                </button>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
