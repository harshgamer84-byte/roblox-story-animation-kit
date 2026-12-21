import React, { useEffect, useRef, useState } from 'react';
import { Camera, Download, Image as ImageIcon, RefreshCw, X } from 'lucide-react';
import type { TimelineProject } from '../types/studio';

type ThumbAspect = '16:9' | '9:16';

interface ThumbnailMakerModalProps {
  timeline: TimelineProject;
  episodeTitle: string;
  onCaptureFrame: (width: number, height: number, timeSec?: number) => string | null;
  onClose: () => void;
  onNotify: (msg: string) => void;
}

const ACCENT_SWATCHES = ['#F59E0B', '#EF4444', '#22D3EE', '#22C55E', '#FACC15'];

export const ThumbnailMakerModal: React.FC<ThumbnailMakerModalProps> = ({
  timeline,
  episodeTitle,
  onCaptureFrame,
  onClose,
  onNotify,
}) => {
  const [thumbAspect, setThumbAspect] = useState<ThumbAspect>('16:9');
  const [selectedShotTime, setSelectedShotTime] = useState<number>(
    timeline.shots[0]?.startSec ?? timeline.currentTimeSec
  );
  const [topHook, setTopHook] = useState(
    episodeTitle.toUpperCase().slice(0, 28) || 'WAIT FOR THE TWIST!'
  );
  const [bottomText, setBottomText] = useState(() => {
    const raw = (timeline.captionCues[0]?.text ?? 'HE LOCKED THE GATE!').trim().toUpperCase();
    if (raw.length <= 28) return raw;
    const clipped = raw.slice(0, 28);
    const lastSpace = clipped.lastIndexOf(' ');
    return (lastSpace > 10 ? clipped.slice(0, lastSpace) : clipped) + '…';
  });
  const [badgeText, setBadgeText] = useState('PLOT TWIST');
  const [accentColor, setAccentColor] = useState('#F59E0B');
  const [vignetteBoost, setVignetteBoost] = useState(true);
  const [rawFrameUrl, setRawFrameUrl] = useState<string | null>(null);

  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const width = thumbAspect === '16:9' ? 1280 : 1080;
  const height = thumbAspect === '16:9' ? 720 : 1920;

  const captureNow = (timeSec?: number) => {
    const dataUrl = onCaptureFrame(width, height, timeSec);
    if (dataUrl) {
      setRawFrameUrl(dataUrl);
    }
  };

  useEffect(() => {
    captureNow(selectedShotTime);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [thumbAspect, selectedShotTime]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const drawOverlay = () => {
      if (vignetteBoost) {
        const grad = ctx.createRadialGradient(
          width * 0.5,
          height * 0.45,
          Math.min(width, height) * 0.25,
          width * 0.5,
          height * 0.5,
          Math.max(width, height) * 0.72
        );
        grad.addColorStop(0, 'rgba(0,0,0,0)');
        grad.addColorStop(1, 'rgba(4,6,12,0.72)');
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, width, height);
      }

      // Corner viral badge
      if (badgeText.trim()) {
        const padX = Math.round(width * 0.035);
        const padY = Math.round(height * 0.045);
        const fontSize = Math.round(Math.min(width, height) * 0.048);
        ctx.save();
        ctx.font = `900 ${fontSize}px Inter, system-ui, sans-serif`;
        const textW = ctx.measureText(badgeText.toUpperCase()).width;
        const boxW = textW + fontSize * 1.1;
        const boxH = fontSize * 1.55;
        ctx.fillStyle = accentColor;
        ctx.beginPath();
        ctx.roundRect(padX, padY, boxW, boxH, 12);
        ctx.fill();
        ctx.fillStyle = '#0B0D12';
        ctx.textAlign = 'left';
        ctx.textBaseline = 'middle';
        ctx.fillText(badgeText.toUpperCase(), padX + fontSize * 0.55, padY + boxH / 2 + 1);
        ctx.restore();
      }

      const drawOutlinedHeadline = (text: string, y: number, color: string, sizeRatio: number) => {
        if (!text.trim()) return;
        const fontSize = Math.round(Math.min(width, height) * sizeRatio);
        ctx.save();
        ctx.font = `900 ${fontSize}px Impact, Inter, system-ui, sans-serif`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.lineJoin = 'round';
        ctx.lineWidth = Math.max(8, Math.round(fontSize * 0.16));
        ctx.strokeStyle = '#07090F';
        ctx.shadowColor = 'rgba(0,0,0,0.85)';
        ctx.shadowBlur = 18;
        ctx.shadowOffsetY = 6;
        ctx.strokeText(text.toUpperCase(), width / 2, y, width * 0.9);
        ctx.fillStyle = color;
        ctx.fillText(text.toUpperCase(), width / 2, y, width * 0.9);
        ctx.restore();
      };

      drawOutlinedHeadline(
        topHook,
        height * (thumbAspect === '16:9' ? 0.13 : 0.14),
        '#FFFFFF',
        thumbAspect === '16:9' ? 0.088 : 0.08
      );
      drawOutlinedHeadline(
        bottomText,
        height * 0.87,
        accentColor,
        thumbAspect === '16:9' ? 0.105 : 0.088
      );
    };

    if (rawFrameUrl) {
      const img = new Image();
      img.onload = () => {
        ctx.clearRect(0, 0, width, height);
        ctx.filter = vignetteBoost ? 'contrast(1.12) saturate(1.15)' : 'none';
        ctx.drawImage(img, 0, 0, width, height);
        ctx.filter = 'none';
        drawOverlay();
      };
      img.src = rawFrameUrl;
    } else {
      ctx.fillStyle = '#0E131F';
      ctx.fillRect(0, 0, width, height);
      drawOverlay();
    }
  }, [rawFrameUrl, topHook, bottomText, badgeText, accentColor, vignetteBoost, width, height, thumbAspect]);

  const handleDownloadPng = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const url = canvas.toDataURL('image/png');
    const a = document.createElement('a');
    a.href = url;
    a.download = `bloxforge_thumbnail_${thumbAspect.replace(':', 'x')}.png`;
    a.click();
    onNotify(`Downloaded ${width}×${height} viral 3D thumbnail (.PNG).`);
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="3D Viral Thumbnail Maker"
      data-testid="thumbnail-maker-modal"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4"
    >
      <div className="flex w-full max-w-4xl flex-col overflow-hidden rounded-xl border border-[#252B37] bg-[#11151E] text-[#F3F4F6] shadow-2xl max-h-[88vh]">
        <div className="flex items-center justify-between border-b border-[#252B37] bg-[#0E1117] px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-7 w-7 items-center justify-center rounded-md bg-amber-500 text-[#0B0D12]">
              <ImageIcon className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-white">3D Viral Thumbnail Maker</h2>
              <p className="text-[11px] text-[#9AA3B5]">
                Snap any shot directly from your 3D stage and composite bold Shorts / YouTube cover typography
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close Thumbnail Maker"
            className="rounded-md p-1.5 text-[#9AA3B5] hover:bg-[#1B212E] hover:text-white cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid flex-1 grid-cols-1 gap-4 overflow-y-auto p-5 lg:grid-cols-12">
          {/* Left: Live Canvas Preview */}
          <div className="flex flex-col items-center justify-center rounded-lg border border-[#252B37] bg-[#07090E] p-3 lg:col-span-7">
            <canvas
              ref={canvasRef}
              data-testid="thumbnail-preview-canvas"
              className={`rounded border border-white/10 shadow-2xl ${
                thumbAspect === '16:9' ? 'w-full h-auto max-h-[380px] object-contain' : 'h-[380px] w-auto object-contain'
              }`}
            />
            <div className="mt-2.5 flex items-center gap-2 text-[11px] text-[#9AA3B5]">
              <span className="font-mono">{width}×{height} PNG</span>
              <button
                type="button"
                onClick={() => captureNow(selectedShotTime)}
                className="inline-flex items-center gap-1 rounded border border-[#2A3142] bg-[#141821] px-2 py-1 text-[11px] text-slate-200 hover:border-amber-400 cursor-pointer"
              >
                <RefreshCw className="h-3 w-3" />
                <span>Re-Snap 3D Stage</span>
              </button>
            </div>
          </div>

          {/* Right: Controls */}
          <div className="space-y-3 lg:col-span-5">
            <div className="grid grid-cols-2 gap-2">
              {(['16:9', '9:16'] as const).map((ratio) => (
                <button
                  key={ratio}
                  type="button"
                  onClick={() => setThumbAspect(ratio)}
                  className={`rounded-md border px-2.5 py-1.5 text-xs font-semibold cursor-pointer ${
                    thumbAspect === ratio
                      ? 'border-amber-500 bg-amber-500/20 text-amber-200'
                      : 'border-[#252B37] bg-[#0B0D12] text-slate-300'
                  }`}
                >
                  {ratio === '16:9' ? '16:9 YouTube' : '9:16 Shorts Cover'}
                </button>
              ))}
            </div>

            {timeline.shots.length > 0 && (
              <label className="flex flex-col gap-1 text-xs">
                <span className="inline-flex items-center gap-1 text-[#9AA3B5]">
                  <Camera className="h-3 w-3" />
                  <span>Capture Shot Frame</span>
                </span>
                <select
                  aria-label="Choose timeline shot for thumbnail"
                  value={selectedShotTime}
                  onChange={(e) => setSelectedShotTime(Number(e.target.value))}
                  className="rounded-md border border-[#2A3142] bg-[#0B0D12] px-2.5 py-1.5 text-xs text-white"
                >
                  {timeline.shots.map((s) => {
                    const mid = Number(((s.startSec + s.endSec) / 2).toFixed(2));
                    return (
                      <option key={s.id} value={mid}>
                        {s.label} ({mid}s)
                      </option>
                    );
                  })}
                </select>
              </label>
            )}

            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[#9AA3B5]">Top Headline</span>
              <input
                type="text"
                aria-label="Top thumbnail headline"
                data-testid="thumbnail-top-hook-input"
                value={topHook}
                onChange={(e) => setTopHook(e.target.value)}
                className="rounded-md border border-[#2A3142] bg-[#0B0D12] px-2.5 py-1.5 text-xs text-white"
              />
            </label>

            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[#9AA3B5]">Bottom Punchline</span>
              <input
                type="text"
                aria-label="Bottom thumbnail punchline"
                value={bottomText}
                onChange={(e) => setBottomText(e.target.value)}
                className="rounded-md border border-[#2A3142] bg-[#0B0D12] px-2.5 py-1.5 text-xs text-white"
              />
            </label>

            <label className="flex flex-col gap-1 text-xs">
              <span className="text-[#9AA3B5]">Corner Badge</span>
              <input
                type="text"
                aria-label="Thumbnail corner badge"
                value={badgeText}
                onChange={(e) => setBadgeText(e.target.value)}
                className="rounded-md border border-[#2A3142] bg-[#0B0D12] px-2.5 py-1.5 text-xs text-white"
              />
            </label>

            <div className="flex items-center justify-between">
              <span className="text-xs text-[#9AA3B5]">Accent Color</span>
              <div className="flex items-center gap-1.5">
                {ACCENT_SWATCHES.map((hex) => (
                  <button
                    key={hex}
                    type="button"
                    aria-label={`Select accent ${hex}`}
                    onClick={() => setAccentColor(hex)}
                    className={`h-6 w-6 rounded-full border-2 cursor-pointer ${
                      accentColor === hex ? 'border-white scale-110' : 'border-transparent'
                    }`}
                    style={{ backgroundColor: hex }}
                  />
                ))}
              </div>
            </div>

            <label className="inline-flex items-center gap-2 text-xs text-slate-200 cursor-pointer">
              <input
                type="checkbox"
                checked={vignetteBoost}
                onChange={(e) => setVignetteBoost(e.target.checked)}
                className="accent-amber-500"
              />
              <span>Cinema Contrast Punch &amp; Vignette</span>
            </label>

            <button
              type="button"
              data-testid="thumbnail-download-btn"
              onClick={handleDownloadPng}
              className="flex w-full items-center justify-center gap-1.5 rounded-md bg-amber-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-amber-400 cursor-pointer"
            >
              <Download className="h-3.5 w-3.5" />
              <span>Download Thumbnail (.PNG)</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
