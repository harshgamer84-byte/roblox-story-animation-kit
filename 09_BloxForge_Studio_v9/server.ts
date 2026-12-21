import 'dotenv/config';
import dns from 'node:dns/promises';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import express from 'express';
import multer from 'multer';
import { WebSocketServer, WebSocket } from 'ws';
import { GoogleGenAI, Modality, type LiveServerMessage } from '@google/genai';
import { cosineSimilarity } from './src/utils/studioLogic.ts';
import {
  buildFallbackAnimaticPlan,
  extractJsonObjectFromText,
  normalizeAnimaticPlan,
  VALID_CAMERA_EFFECTS,
  VALID_CAMERA_PRESETS,
  VALID_DIORAMA_IDS,
  VALID_EASINGS,
  VALID_EXPRESSIONS,
  VALID_LIGHTING_PRESETS,
  VALID_POSES,
  VALID_VFX_TYPES,
  type AnimaticCharacterInput,
} from './src/utils/scriptToTimelineLogic.ts';
import {
  buildDeterministicBlueprintFromPrompt,
  isBlockedIpAddress,
  normalizeProceduralBlueprint,
  validateExternalAssetUrl,
} from './src/utils/assetForgeLogic.ts';
import type { EnvironmentDioramaId, ProceduralAssetBlueprint } from './src/types/studio';

const BLENDER_REPO_PATH_REGEX = /^[a-zA-Z0-9._/-]+$/;

function validateBlenderRepoPath(
  rawPath: unknown
): { ok: true; path: string } | { ok: false; error: string } {
  if (typeof rawPath !== 'string') {
    return { ok: false, error: 'Model path must be a non-empty string.' };
  }
  const trimmed = rawPath.trim();
  if (!trimmed || trimmed.length > 260) {
    return { ok: false, error: 'Model path is empty or exceeds maximum length.' };
  }
  if (trimmed.startsWith('/')) {
    return { ok: false, error: 'Model path must not start with "/".' };
  }
  if (trimmed.includes('..') || trimmed.includes('//') || trimmed.includes('\\')) {
    return { ok: false, error: 'Model path contains forbidden path traversal segments.' };
  }
  if (!trimmed.endsWith('.glb')) {
    return { ok: false, error: 'Model path must end with ".glb".' };
  }
  if (!BLENDER_REPO_PATH_REGEX.test(trimmed)) {
    return { ok: false, error: 'Model path contains invalid characters.' };
  }
  return { ok: true, path: trimmed };
}

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PORT = Number(process.env.PORT) || 3000;
const isProd = process.env.NODE_ENV === 'production';

// Shared v1 Gemini client (default for Gemini 4 models, embeddings, and Deep Research agent)
const ai = new GoogleGenAI({
  apiKey: process.env.GEMINI_API_KEY,
  httpOptions: {
    headers: {
      'User-Agent': 'aistudio-build',
    },
  },
});

// Dedicated v1beta client for Decisions API (gemini-decision-2)
const decisionsAi = new GoogleGenAI({
  apiKey: process.env.GEMINI_API_KEY,
  apiVersion: 'v1beta',
  httpOptions: {
    headers: {
      'User-Agent': 'aistudio-build',
    },
  },
});

// Dedicated v1beta client for Nano Banana 3 layered SVG & transparent image generation
const imageBetaAi = new GoogleGenAI({
  apiKey: process.env.GEMINI_API_KEY,
  apiVersion: 'v1beta',
  httpOptions: {
    timeout: 300_000,
    headers: {
      'User-Agent': 'aistudio-build',
    },
  },
});

// Dedicated v1beta client for pre-recorded audio transcription (gemini-3.5-transcribe)
const audioAi = new GoogleGenAI({
  apiKey: process.env.GEMINI_API_KEY,
  apiVersion: 'v1beta',
  httpOptions: {
    headers: {
      'User-Agent': 'aistudio-build',
    },
  },
});

// Dedicated v1beta client for Live API streaming transcription (gemini-3.5-transcribe-live)
const liveAi = new GoogleGenAI({
  apiKey: process.env.GEMINI_API_KEY,
  apiVersion: 'v1beta',
  httpOptions: {
    headers: {
      'User-Agent': 'aistudio-build',
    },
  },
});

const upload = multer({
  storage: multer.memoryStorage(),
  limits: { fileSize: 45 * 1024 * 1024 },
});

function formatGeminiError(err: unknown): {
  status: number;
  error: string;
  requiresPaidKey?: boolean;
} {
  const message = err instanceof Error ? err.message : String(err);
  const statusRaw =
    typeof err === 'object' && err !== null && 'status' in err
      ? Number((err as { status?: number }).status)
      : 500;
  const status = Number.isFinite(statusRaw) && statusRaw >= 400 && statusRaw < 600 ? statusRaw : 500;
  const requiresPaidKey =
    status === 429 ||
    status === 403 ||
    /RESOURCE_EXHAUSTED|PERMISSION_DENIED|billing|paid|quota/i.test(message);

  if (!process.env.GEMINI_API_KEY) {
    return {
      status: 503,
      error: 'GEMINI_API_KEY is not configured. Add an API key in Settings > Secrets to run AI analysis.',
      requiresPaidKey: true,
    };
  }

  return {
    status,
    error: requiresPaidKey
      ? `${message} — If using a paid-tier model, attach a billing-enabled API key in Settings > Secrets.`
      : message,
    requiresPaidKey,
  };
}

function extractFullOutputText(steps: Array<Record<string, unknown>> | undefined): string {
  let full = '';
  for (const step of steps ?? []) {
    if (step.type === 'model_output' && Array.isArray(step.content)) {
      for (const block of step.content as Array<{ type?: string; text?: string }>) {
        if (block.type === 'text' && block.text) {
          full += block.text;
        }
      }
    }
  }
  return full;
}

function extractThoughtSummaries(steps: Array<Record<string, unknown>> | undefined): string[] {
  const thoughts: string[] = [];
  for (const step of steps ?? []) {
    if (step.type === 'thought' && Array.isArray(step.summary)) {
      const joined = (step.summary as Array<{ type?: string; text?: string }>)
        .filter((c) => c.type === 'text' && c.text)
        .map((c) => c.text)
        .join('');
      if (joined.trim()) thoughts.push(joined.trim());
    }
  }
  return thoughts;
}

function extractUrlCitations(
  steps: Array<Record<string, unknown>> | undefined
): Array<{ url: string; title?: string }> {
  const seen = new Set<string>();
  const sources: Array<{ url: string; title?: string }> = [];
  for (const step of steps ?? []) {
    if (step.type === 'model_output' && Array.isArray(step.content)) {
      for (const block of step.content as Array<{
        type?: string;
        annotations?: Array<{ type?: string; url?: string; title?: string }>;
      }>) {
        if (block.type === 'text' && Array.isArray(block.annotations)) {
          for (const ann of block.annotations) {
            if (ann.type === 'url_citation' && ann.url && !seen.has(ann.url)) {
              seen.add(ann.url);
              sources.push({ url: ann.url, title: ann.title });
            }
          }
        }
      }
    }
  }
  return sources;
}

async function startServer() {
  const app = express();
  app.use(express.json({ limit: '30mb' }));

  // 1. Video & Image Parameter Extractor (gemini-4-neon)
  app.post('/api/ai/analyze-media', upload.single('file'), async (req, res) => {
    try {
      const file = req.file;
      if (!file) {
        res.status(400).json({ error: 'Please upload a video or image file to analyze.' });
        return;
      }
      const focusNotes = String(req.body.notes ?? '').trim();
      const channelName = String(req.body.channelName ?? 'Unassigned Channel').trim();
      const isVideo = file.mimetype.startsWith('video/');
      const isImage = file.mimetype.startsWith('image/');

      if (!isVideo && !isImage) {
        res.status(400).json({
          error: `Unsupported media MIME type (${file.mimetype}). Upload an MP4/WebM/MOV video or PNG/JPEG/WebP image.`,
        });
        return;
      }

      const base64Data = file.buffer.toString('base64');
      const mediaBlock = isVideo
        ? { type: 'video' as const, mime_type: file.mimetype, data: base64Data }
        : { type: 'image' as const, mime_type: file.mimetype, data: base64Data };

      const prompt = `Analyze this Roblox 3D animation ${isVideo ? 'video' : 'frame'} from channel "${channelName}" in deep technical detail.
${focusNotes ? `User focus notes: ${focusNotes}` : ''}
Extract EXACT numeric parameter values wherever visible or inferable from cinematography:
- Lighting shifts (occasion, timestamp in seconds, color temperature Kelvin, key/fill/rim intensity, fog density, exposure)
- Voice & sound effects profile (pitch, EQ, reverb RT60, compression, LUFS, delivery style)
- Facial expression changes (when and why, transition frames, brow/eye/mouth shape)
- Hair flow & limb choreography (hair sway lag ms, head/arm/leg movement angles, hitstop frames, bobbing)
- Visual effects (splash, fire, water, rocks, gas/smoke, shattering, cracking, bobbing, burning, charring)
- Characters present (silhouette, clothing colors, rig style, accessories)
- Full reusable script / beat transcript.`;

      const interaction = await ai.interactions.create({
        model: 'gemini-4-neon',
        input: [mediaBlock, { type: 'text', text: prompt }],
        response_format: {
          type: 'text',
          mime_type: 'application/json',
          schema: {
            type: 'object',
            properties: {
              summary: { type: 'string' },
              estimatedFps: { type: 'number' },
              fovRange: { type: 'string' },
              lightingShifts: {
                type: 'array',
                items: {
                  type: 'object',
                  properties: {
                    occasion: { type: 'string' },
                    timestampSec: { type: 'number' },
                    fromKelvin: { type: 'number' },
                    toKelvin: { type: 'number' },
                    transitionMs: { type: 'number' },
                    keyIntensity: { type: 'number' },
                    fogDensity: { type: 'number' },
                  },
                  required: ['occasion', 'toKelvin', 'transitionMs'],
                },
              },
              voiceAndSfx: {
                type: 'array',
                items: {
                  type: 'object',
                  properties: {
                    name: { type: 'string' },
                    pitchSemitones: { type: 'number' },
                    reverbRt60Sec: { type: 'number' },
                    targetLufs: { type: 'number' },
                    notes: { type: 'string' },
                  },
                  required: ['name', 'notes'],
                },
              },
              expressionChanges: {
                type: 'array',
                items: {
                  type: 'object',
                  properties: {
                    expression: { type: 'string' },
                    triggerOccasion: { type: 'string' },
                    transitionFrames: { type: 'number' },
                  },
                  required: ['expression', 'triggerOccasion'],
                },
              },
              bodyAndHairMotion: {
                type: 'array',
                items: {
                  type: 'object',
                  properties: {
                    situation: { type: 'string' },
                    hairFlowNotes: { type: 'string' },
                    limbMovementNotes: { type: 'string' },
                  },
                  required: ['situation', 'limbMovementNotes'],
                },
              },
              vfxDetected: {
                type: 'array',
                items: {
                  type: 'object',
                  properties: {
                    effectName: { type: 'string' },
                    category: { type: 'string' },
                    triggerOccasion: { type: 'string' },
                    particleRatePerSec: { type: 'number' },
                    notes: { type: 'string' },
                  },
                  required: ['effectName', 'triggerOccasion'],
                },
              },
              charactersDetected: {
                type: 'array',
                items: {
                  type: 'object',
                  properties: {
                    name: { type: 'string' },
                    role: { type: 'string' },
                    visualDesign: { type: 'string' },
                  },
                  required: ['name', 'role'],
                },
              },
              reusableScript: { type: 'string' },
            },
            required: ['summary', 'lightingShifts', 'expressionChanges', 'vfxDetected', 'reusableScript'],
          },
        },
        store: false,
      });

      const rawText = interaction.output_text?.trim() || '{}';
      const parsed = JSON.parse(rawText);
      res.json({ model: 'gemini-4-neon', mediaType: isVideo ? 'video' : 'image', analysis: parsed });
    } catch (err) {
      const formatted = formatGeminiError(err);
      res.status(formatted.status).json(formatted);
    }
  });

  // 2. Document & Script File Analyzer (gemini-4-hydrogen)
  app.post('/api/ai/analyze-doc', upload.single('file'), async (req, res) => {
    try {
      const file = req.file;
      if (!file) {
        res.status(400).json({ error: 'Please upload a PDF, DOCX, XLSX, or PPTX file.' });
        return;
      }
      const question =
        String(req.body.question ?? '').trim() ||
        'Summarize key animation parameters, scene beats, lighting cues, VFX requirements, and character breakdowns from this document.';

      const allowedMimes = new Set([
        'application/pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'application/vnd.openxmlformats-officedocument.presentationml.presentation',
        'text/plain',
        'text/markdown',
      ]);

      const mimeType = allowedMimes.has(file.mimetype) ? file.mimetype : 'application/pdf';
      const base64Data = file.buffer.toString('base64');

      const interaction = await ai.interactions.create({
        model: 'gemini-4-hydrogen',
        input: [
          {
            type: 'document',
            mime_type: mimeType,
            data: base64Data,
          },
          {
            type: 'text',
            text: question,
          },
        ],
        system_instruction:
          'You are a senior Roblox 3D animation technical director. Ground every extracted metric, beat, and parameter strictly in the uploaded document.',
        store: false,
      });

      res.json({
        model: 'gemini-4-hydrogen',
        fileName: file.originalname,
        mimeType,
        answer: interaction.output_text ?? '',
      });
    } catch (err) {
      const formatted = formatGeminiError(err);
      res.status(formatted.status).json(formatted);
    }
  });

  // 3. Pre-recorded Audio Transcription (gemini-3.5-transcribe on v1beta)
  app.post('/api/ai/transcribe-audio', upload.single('file'), async (req, res) => {
    try {
      const file = req.file;
      if (!file) {
        res.status(400).json({ error: 'Please upload an audio file (.mp3, .wav, .webm, .m4a).' });
        return;
      }

      const base64Audio = file.buffer.toString('base64');
      const mimeType = file.mimetype || 'audio/mp3';

      const interaction = await audioAi.interactions.create({
        model: 'gemini-3.5-transcribe',
        input: [
          {
            type: 'audio',
            data: base64Audio,
            mime_type: mimeType,
          },
          {
            type: 'text',
            text: 'Transcribe this Roblox animation voiceover accurately with speaker cues, vocal pacing pauses, and notable voice-effect cues (whisper, echo, shout, pitch shift) in brackets.',
          },
        ],
        store: false,
      });

      res.json({
        model: 'gemini-3.5-transcribe',
        fileName: file.originalname,
        transcript: interaction.output_text ?? '',
      });
    } catch (err) {
      const formatted = formatGeminiError(err);
      res.status(formatted.status).json(formatted);
    }
  });

  // 4. High Thinking Script Combiner & Cinematic Director (gemini-4-carbon, thinking_level: "high", no max_output_tokens)
  app.post('/api/ai/high-thinking', async (req, res) => {
    try {
      const { prompt, contextBrief } = req.body as { prompt?: string; contextBrief?: string };
      if (!prompt?.trim()) {
        res.status(400).json({ error: 'Please enter a script synthesis or animation engineering prompt.' });
        return;
      }

      const fullInput = contextBrief
        ? `${contextBrief}\n\nDirector Request:\n${prompt.trim()}`
        : prompt.trim();

      const interaction = await ai.interactions.create({
        model: 'gemini-4-carbon',
        input: fullInput,
        system_instruction:
          'You are an elite Roblox 3D story animation showrunner and Blender/Roblox Studio lighting director. Synthesize reusable viral story scripts with exact shot-by-shot timestamps, lighting shifts (Kelvin, exposure, transition ms), facial expression cues, hair/limb choreography, VFX triggers (fire, splash, shatter, smoke, charring), voice DSP chains, and Roblox Luau implementation snippets.',
        generation_config: {
          thinking_level: 'high',
        },
        store: false,
      });

      const thoughts = extractThoughtSummaries(
        interaction.steps as unknown as Array<Record<string, unknown>>
      );

      res.json({
        model: 'gemini-4-carbon',
        thinkingLevel: 'high',
        output: interaction.output_text ?? '',
        thoughts,
      });
    } catch (err) {
      const formatted = formatGeminiError(err);
      res.status(formatted.status).json(formatted);
    }
  });

  // 5. Calibrated Viral Quality Scorer & Channel Router (gemini-decision-2 via Decisions API on v1beta)
  app.post('/api/ai/decision-score', async (req, res) => {
    try {
      const { payloadText } = req.body as { payloadText?: string };
      if (!payloadText?.trim()) {
        res.status(400).json({ error: 'Provide a script or channel parameter spec to score.' });
        return;
      }

      const productionCriteria = [
        'Flat amateur look: static lighting, default R6 stiffness, weak hook',
        'Basic story edit: readable plot but flat ambient light and minimal VFX',
        'Solid viral short: clear lighting shift, expressive face changes, clean voice',
        'High-craft Roblox cinema: PBR contrast, dynamic camera FOV, synced VFX and hair physics',
        'Flagship viral benchmark: movie-grade lighting shifts, layered SFX/voice, precise choreography',
      ];

      const result = await decisionsAi.decisions.create({
        model: 'gemini-decision-2',
        input: [{ type: 'text', text: payloadText.trim() }],
        questions: {
          viral_hook: {
            type: 'noul',
            instructions:
              'Does this Roblox animation brief establish a compelling visual or emotional hook within the first 3 seconds?',
            criteria: {
              true_description: 'Immediate conflict, dramatic lighting shift, or strong visual mystery in opening seconds.',
              false_description: 'Slow generic intro, static wide shot, or unclear opening stakes.',
            },
          },
          cinematic_lighting: {
            type: 'noul',
            instructions:
              'Does this specification use intentional cinematic lighting shifts and warm/cool contrast rather than flat uniform lighting?',
            criteria: {
              true_description: 'Defines specific Kelvin/color transitions, rim lighting, or mood shifts tied to story beats.',
              false_description: 'Static uniform lighting or no lighting shift parameters.',
            },
          },
          style_bucket: {
            type: 'choice',
            instructions:
              'Which viral Roblox animation channel archetype best matches this video or script specification?',
            criteria: {
              cinema_drama: 'High-contrast PBR drama, 24fps stepped keyframes, deep narration, emotional betrayals.',
              hyper_comedy: 'Fast-cut 60fps comedy/action, bright high-key lighting, pitched SFX, squash and stretch.',
              noir_horror: 'Dark foggy suspense, handheld camera trauma, whispered reverb, dread pacing.',
              mythic_vfx: 'High-octane combat/powers, heavy fire/shatter/water VFX particles, hitstop impacts.',
              other: 'Does not clearly fit the four archetypes above.',
            },
          },
          production_quality: {
            type: 'score',
            instructions:
              'Rate the overall cinematic visual craft and viral production readiness of this Roblox animation spec.',
            criteria: productionCriteria,
          },
        },
      });

      const answers = result.answers ?? {};
      const viralHook = answers.viral_hook?.type === 'noul'
        ? { noul: answers.viral_hook.noul, confidence: answers.viral_hook.confidence }
        : { noul: 0.5, confidence: 0.5 };
      const cinematicLighting = answers.cinematic_lighting?.type === 'noul'
        ? { noul: answers.cinematic_lighting.noul, confidence: answers.cinematic_lighting.confidence }
        : { noul: 0.5, confidence: 0.5 };
      const styleBucket = answers.style_bucket?.type === 'choice'
        ? {
            choice: answers.style_bucket.choice,
            confidence: answers.style_bucket.confidence,
            probabilities: answers.style_bucket.probabilities,
          }
        : { choice: 'other', confidence: 0.5, probabilities: {} };
      const prodScore = answers.production_quality?.type === 'score'
        ? {
            score: answers.production_quality.score,
            normalized: answers.production_quality.score / (productionCriteria.length - 1),
            confidence: answers.production_quality.confidence,
            legend: answers.production_quality.legend,
            probabilities: answers.production_quality.probabilities,
          }
        : { score: 0, normalized: 0, confidence: 0, legend: {}, probabilities: {} };

      res.json({
        model: 'gemini-decision-2',
        result: {
          viral_hook: viralHook,
          cinematic_lighting: cinematicLighting,
          style_bucket: styleBucket,
          production_quality: prodScore,
        },
      });
    } catch (err) {
      const formatted = formatGeminiError(err);
      res.status(formatted.status).json(formatted);
    }
  });

  // 6. Semantic Search & Match (gemini-embedding-2 via ai.models.embedContent)
  app.post('/api/ai/semantic-search', async (req, res) => {
    try {
      const { query, corpus } = req.body as {
        query?: string;
        corpus?: Array<{ id: string; kind: string; title: string; subtitle: string; text: string }>;
      };
      if (!query?.trim() || !Array.isArray(corpus) || corpus.length === 0) {
        res.status(400).json({ error: 'Provide a non-empty search query and corpus items.' });
        return;
      }

      const limitedCorpus = corpus.slice(0, 48);
      const contents = [query.trim(), ...limitedCorpus.map((c) => `${c.title}. ${c.text}`)];

      const embedResult = await ai.models.embedContent({
        model: 'gemini-embedding-2',
        contents,
      });

      const embeddings = embedResult.embeddings ?? [];
      const queryValues = embeddings[0]?.values;
      if (!queryValues || embeddings.length < 2) {
        res.status(502).json({ error: 'Embedding service returned no vectors.' });
        return;
      }

      const ranked = limitedCorpus
        .map((item, idx) => {
          const vec = embeddings[idx + 1]?.values ?? [];
          return {
            id: item.id,
            kind: item.kind,
            title: item.title,
            subtitle: item.subtitle,
            score: cosineSimilarity(queryValues, vec),
          };
        })
        .sort((a, b) => b.score - a.score)
        .slice(0, 12);

      res.json({ model: 'gemini-embedding-2', results: ranked });
    } catch (err) {
      const formatted = formatGeminiError(err);
      res.status(formatted.status).json(formatted);
    }
  });

  // 7. Google Search Grounding (gemini-4-hydrogen + google_search)
  app.post('/api/ai/search-grounding', async (req, res) => {
    try {
      const { query } = req.body as { query?: string };
      if (!query?.trim()) {
        res.status(400).json({ error: 'Enter a search query for viral Roblox channels, Roblox Studio PBR lighting, or 3D asset sources.' });
        return;
      }

      const interaction = await ai.interactions.create({
        model: 'gemini-4-hydrogen',
        input: query.trim(),
        system_instruction:
          'Provide accurate, up-to-date technical answers for Roblox 3D story animation production, Blender/Roblox Studio workflows, PBR lighting settings, and viral animation channel benchmarks. Cite live web findings clearly.',
        tools: [{ type: 'google_search' }],
        store: false,
      });

      const sources = extractUrlCitations(
        interaction.steps as unknown as Array<Record<string, unknown>>
      );

      res.json({
        model: 'gemini-4-hydrogen',
        answer: interaction.output_text ?? '',
        sources,
      });
    } catch (err) {
      const formatted = formatGeminiError(err);
      res.status(formatted.status).json(formatted);
    }
  });

  // 8. Autonomous Deep Research Agent (deep-research-preview-04-2026)
  app.post('/api/ai/deep-research/start', async (req, res) => {
    try {
      const { topic } = req.body as { topic?: string };
      if (!topic?.trim()) {
        res.status(400).json({ error: 'Enter a deep research topic.' });
        return;
      }

      const interaction = await ai.interactions.create({
        agent: 'deep-research-preview-04-2026',
        input: topic.trim(),
        agent_config: {
          type: 'deep-research',
          thinking_summaries: 'auto',
        },
        background: true,
      });

      res.json({
        agent: 'deep-research-preview-04-2026',
        interactionId: interaction.id,
        status: interaction.status ?? 'in_progress',
      });
    } catch (err) {
      const formatted = formatGeminiError(err);
      res.status(formatted.status).json(formatted);
    }
  });

  app.get('/api/ai/deep-research/:id', async (req, res) => {
    try {
      const interactionId = req.params.id;
      if (!interactionId || !/^[A-Za-z0-9_.-]+$/.test(interactionId)) {
        res.status(400).json({ error: 'Invalid interaction ID.' });
        return;
      }

      const result = await ai.interactions.get(interactionId);
      const steps = (result.steps ?? []) as unknown as Array<Record<string, unknown>>;
      const report = extractFullOutputText(steps);
      const thoughts = extractThoughtSummaries(steps);
      const sources = extractUrlCitations(steps);

      res.json({
        interactionId: result.id,
        status: result.status,
        report,
        thoughts,
        sources,
        stepCount: steps.length,
        error:
          (result as unknown as { error?: unknown; errors?: unknown }).error ??
          (result as unknown as { errors?: unknown }).errors ??
          null,
      });
    } catch (err) {
      const formatted = formatGeminiError(err);
      res.status(formatted.status).json(formatted);
    }
  });

  // 9. Editable Layered SVG & Transparent Cutout Generator (gemini-nano-banana-3 on v1beta)
  app.post('/api/ai/layered-svg', async (req, res) => {
    try {
      const { prompt, mode = 'svg_layering', aspectRatio = '16:9' } = req.body as {
        prompt?: string;
        mode?: 'svg_layering' | 'transparent_cutout';
        aspectRatio?: string;
      };
      if (!prompt?.trim()) {
        res.status(400).json({ error: 'Enter a prompt describing the Roblox decal, storyboard, or graphic layers.' });
        return;
      }

      if (mode === 'transparent_cutout') {
        const interaction = await imageBetaAi.interactions.create({
          model: 'gemini-nano-banana-3',
          input: prompt.trim(),
          response_format: {
            type: 'image',
            mime_type: 'image/png',
            background: 'transparent',
            aspect_ratio: aspectRatio as '1:1' | '16:9' | '4:3' | '9:16',
            image_size: '1K',
          },
          store: false,
        });
        const img = interaction.output_image;
        if (!img?.data) {
          res.status(502).json({ error: 'No image output returned by Nano Banana 3.' });
          return;
        }
        res.json({
          model: 'gemini-nano-banana-3',
          mode,
          previewDataUrl: `data:${img.mime_type || 'image/png'};base64,${img.data}`,
        });
        return;
      }

      // Layered SVG generation via v1beta task: "svg_layering" (single-turn, no tools)
      const interaction = await imageBetaAi.interactions.create({
        model: 'gemini-nano-banana-3',
        input: prompt.trim(),
        generation_config: {
          image_config: { task: 'svg_layering' },
          thinking_level: 'medium',
        },
        response_format: {
          type: 'image',
          aspect_ratio: aspectRatio as '1:1' | '16:9' | '4:3' | '9:16',
        },
        store: false,
      });

      let svgMarkup = '';
      let previewDataUrl = '';

      for (const step of interaction.steps ?? []) {
        if (step.type === 'model_output') {
          for (const block of step.content ?? []) {
            if (block.type === 'image' && block.data) {
              if (block.mime_type === 'image/svg+xml') {
                svgMarkup = Buffer.from(block.data, 'base64').toString('utf-8');
              } else {
                previewDataUrl = `data:${block.mime_type || 'image/png'};base64,${block.data}`;
              }
            }
          }
        }
      }

      if (!svgMarkup && interaction.output_image?.data) {
        if (interaction.output_image.mime_type === 'image/svg+xml') {
          svgMarkup = Buffer.from(interaction.output_image.data, 'base64').toString('utf-8');
        } else {
          previewDataUrl = `data:${interaction.output_image.mime_type || 'image/png'};base64,${interaction.output_image.data}`;
        }
      }

      res.json({
        model: 'gemini-nano-banana-3',
        mode: 'svg_layering',
        svgMarkup,
        previewDataUrl,
      });
    } catch (err) {
      const formatted = formatGeminiError(err);
      res.status(formatted.status).json(formatted);
    }
  });

  // 9a. Script-to-3D-Animatic Director (gemini-4-neon with deterministic fallback)
  const MAX_SCRIPT_CHARS = 20000;
  const ANIMATIC_AI_TIMEOUT_MS = 6500;
  let animaticAiCooldownUntil = 0;

  app.post('/api/ai/script-to-timeline', async (req, res) => {
    const body = (req.body ?? {}) as {
      scriptText?: unknown;
      title?: unknown;
      characters?: unknown;
      dioramas?: unknown;
    };

    if (typeof body.scriptText !== 'string' || !body.scriptText.trim()) {
      res.status(400).json({ error: 'Provide a non-empty scriptText to convert into a 3D animatic.' });
      return;
    }

    const trimmedScript = body.scriptText.trim();
    if (trimmedScript.length > MAX_SCRIPT_CHARS) {
      res.status(400).json({
        error: `Script text exceeds maximum allowed length of ${MAX_SCRIPT_CHARS} characters.`,
      });
      return;
    }

    const safeTitle =
      typeof body.title === 'string' && body.title.trim()
        ? body.title.trim().slice(0, 120)
        : undefined;

    const safeCharacters: AnimaticCharacterInput[] = Array.isArray(body.characters)
      ? body.characters
          .slice(0, 24)
          .filter((c): c is Record<string, unknown> => Boolean(c) && typeof c === 'object')
          .map((c, idx) => ({
            id:
              typeof c.id === 'string' && c.id.trim()
                ? c.id.trim().slice(0, 64)
                : `char-${idx + 1}`,
            name:
              typeof c.name === 'string' && c.name.trim()
                ? c.name.trim().slice(0, 48)
                : `Actor ${idx + 1}`,
            ...(typeof c.role === 'string' && c.role.trim()
              ? { role: c.role.trim().slice(0, 48) }
              : {}),
            ...(typeof c.accentHex === 'string' && /^#[0-9a-fA-F]{6}$/.test(c.accentHex.trim())
              ? { accentHex: c.accentHex.trim() }
              : {}),
          }))
      : [];

    const safeDioramas: EnvironmentDioramaId[] = Array.isArray(body.dioramas)
      ? body.dioramas
          .slice(0, 20)
          .filter(
            (d): d is EnvironmentDioramaId =>
              typeof d === 'string' &&
              (VALID_DIORAMA_IDS as readonly string[]).includes(d)
          )
      : [...VALID_DIORAMA_IDS];

    const effectiveDioramas = safeDioramas.length > 0 ? safeDioramas : [...VALID_DIORAMA_IDS];

    const respondWithFallback = (reason: string) => {
      const plan = buildFallbackAnimaticPlan(trimmedScript, safeCharacters, {
        title: safeTitle,
        dioramas: effectiveDioramas,
      });
      res.json({
        model: 'gemini-4-neon',
        source: 'fallback',
        fallbackReason: reason,
        plan,
      });
    };

    if (!process.env.GEMINI_API_KEY) {
      respondWithFallback('GEMINI_API_KEY is not configured; generated deterministic animatic.');
      return;
    }

    if (Date.now() < animaticAiCooldownUntil) {
      respondWithFallback('AI director temporarily rate-limited; generated deterministic animatic.');
      return;
    }

    try {
      const characterRoster =
        safeCharacters.length > 0
          ? safeCharacters
              .map((c) => `- id: "${c.id}", name: "${c.name}"${c.role ? `, role: "${c.role}"` : ''}`)
              .join('\n')
          : '- id: "char-kael", name: "Kael"\n- id: "char-vex", name: "Vex"';

      const prompt = `Direct the following Roblox story script into a multi-shot 3D cinema animatic plan.
${safeTitle ? `Story Title: ${safeTitle}\n` : ''}
Available Characters (use their exact actorId):
${characterRoster}

Available Environment Dioramas (pick the best matching dioramaId):
${effectiveDioramas.join(', ')}

Directing Rules:
- Break the script into contiguous cinematic shots, each 2.5 to 4.5 seconds long (startSec/endSec continuous from 0, total <= 180s).
- Vary cameraPreset across shots (establishing, hero, closeup, over_shoulder, low_angle, orbit_wide) to keep pacing viral and dynamic.
- Match lightingPreset, expression, pose, vfxType, and cameraEffect closely to each beat's emotion and action.
- Include captionSpeaker, concise high-impact captionText, and chapterBadge on shots with dialogue/narration.
- If there is a dramatic plot twist or sudden reveal, add 1 short deadSilenceZones window (0.8s-1.6s) right on the twist beat.

Script:
"""
${trimmedScript}
"""`;

      let timeoutHandle: ReturnType<typeof setTimeout> | null = null;
      const aiPromise = ai.interactions.create({
        model: 'gemini-4-neon',
        system_instruction:
          'You are a lead Roblox 3D cinema director. Output strictly valid JSON conforming to the provided schema with no extra commentary.',
        input: prompt,
        response_format: {
          type: 'text',
          mime_type: 'application/json',
          schema: {
            type: 'object',
            properties: {
              title: { type: 'string' },
              fps: { type: 'number' },
              dioramaId: { type: 'string', enum: [...effectiveDioramas] },
              shots: {
                type: 'array',
                items: {
                  type: 'object',
                  properties: {
                    title: { type: 'string' },
                    startSec: { type: 'number' },
                    endSec: { type: 'number' },
                    cameraPreset: { type: 'string', enum: [...VALID_CAMERA_PRESETS] },
                    easing: { type: 'string', enum: [...VALID_EASINGS] },
                    cameraEffect: { type: 'string', enum: [...VALID_CAMERA_EFFECTS] },
                    lightingPreset: { type: 'string', enum: [...VALID_LIGHTING_PRESETS] },
                    vfxType: { type: 'string', enum: [...VALID_VFX_TYPES] },
                    actorId: { type: 'string' },
                    expression: { type: 'string', enum: [...VALID_EXPRESSIONS] },
                    pose: { type: 'string', enum: [...VALID_POSES] },
                    captionSpeaker: { type: 'string' },
                    captionText: { type: 'string' },
                    chapterBadge: { type: 'string' },
                  },
                  required: [
                    'title',
                    'startSec',
                    'endSec',
                    'cameraPreset',
                    'lightingPreset',
                    'expression',
                    'pose',
                    'vfxType',
                  ],
                },
              },
              deadSilenceZones: {
                type: 'array',
                items: {
                  type: 'object',
                  properties: {
                    label: { type: 'string' },
                    startSec: { type: 'number' },
                    endSec: { type: 'number' },
                  },
                  required: ['startSec', 'endSec'],
                },
              },
            },
            required: ['dioramaId', 'shots'],
          },
        },
        store: false,
      });

      // Prevent unhandled rejection if timeout wins the race while SDK retries in background
      aiPromise.catch((bgErr: unknown) => {
        const msg = bgErr instanceof Error ? bgErr.message : String(bgErr);
        if (msg.includes('429') || msg.toLowerCase().includes('rate limit')) {
          animaticAiCooldownUntil = Date.now() + 120_000;
        }
      });

      const interaction = await Promise.race([
        aiPromise,
        new Promise<never>((_, reject) => {
          timeoutHandle = setTimeout(() => reject(new Error('ANIMATIC_AI_TIMEOUT')), ANIMATIC_AI_TIMEOUT_MS);
        }),
      ]).finally(() => {
        if (timeoutHandle) clearTimeout(timeoutHandle);
      });

      const rawText = interaction.output_text ?? '';
      const parsed = extractJsonObjectFromText(rawText);
      const normalized = normalizeAnimaticPlan(
        parsed,
        trimmedScript,
        safeCharacters,
        effectiveDioramas
      );

      if (!normalized) {
        respondWithFallback('AI response could not be validated; generated deterministic animatic.');
        return;
      }

      res.json({
        model: 'gemini-4-neon',
        source: 'ai',
        plan: normalized,
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      if (
        msg.includes('429') ||
        msg.toLowerCase().includes('rate limit') ||
        msg === 'ANIMATIC_AI_TIMEOUT'
      ) {
        animaticAiCooldownUntil = Date.now() + 120_000;
      }
      respondWithFallback('AI director unavailable; generated deterministic animatic.');
    }
  });

  // 9b. Live Blender 3D Asset Repository Proxy (harshgamer84-byte/roblox-story-animation-kit@main)
  const BLENDER_REPO_BASE =
    'https://raw.githubusercontent.com/harshgamer84-byte/roblox-story-animation-kit/main/';
  const BLENDER_MANIFEST_URL = `${BLENDER_REPO_BASE}blender_asset_manifest.json`;
  const MANIFEST_TTL_MS = 5 * 60 * 1000;
  const MAX_MODEL_CACHE_ITEMS = 40;
  const MAX_MODEL_BYTES = 35 * 1024 * 1024;

  let cachedManifest: {
    expiresAt: number;
    payload: {
      schemaVersion: number;
      totalAssets: number;
      generatedAt?: string;
      categories: unknown[];
      assets: unknown[];
    };
  } | null = null;

  const modelBufferCache = new Map<string, Buffer>();

  app.get('/api/blender-library/manifest', async (req, res) => {
    try {
      const forceRefresh = req.query.refresh === '1' || req.query.refresh === 'true';
      const now = Date.now();
      if (!forceRefresh && cachedManifest && now < cachedManifest.expiresAt) {
        res.setHeader('Cache-Control', 'public, max-age=60');
        res.json(cachedManifest.payload);
        return;
      }

      const upstream = await fetch(BLENDER_MANIFEST_URL, {
        headers: { Accept: 'application/json', 'User-Agent': 'BloxForge-Studio' },
        signal: AbortSignal.timeout(15_000),
      });

      if (!upstream.ok) {
        res.status(502).json({
          error: `GitHub manifest fetch failed (HTTP ${upstream.status}).`,
        });
        return;
      }

      const raw = (await upstream.json()) as Record<string, unknown>;
      const categories = Array.isArray(raw.categories) ? raw.categories : [];
      const assets = Array.isArray(raw.assets) ? raw.assets : [];
      const payload = {
        schemaVersion: Number(raw.schemaVersion ?? 1),
        totalAssets: Number(raw.totalAssets ?? assets.length),
        ...(typeof raw.generatedAt === 'string' ? { generatedAt: raw.generatedAt } : {}),
        categories,
        assets,
      };

      cachedManifest = {
        expiresAt: now + MANIFEST_TTL_MS,
        payload,
      };

      res.setHeader('Cache-Control', 'public, max-age=60');
      res.json(payload);
    } catch (err) {
      res.status(502).json({
        error:
          err instanceof Error
            ? `Unable to reach Blender asset manifest: ${err.message}`
            : 'Unable to reach Blender asset manifest.',
      });
    }
  });

  app.get('/api/blender-library/model', async (req, res) => {
    try {
      const validation = validateBlenderRepoPath(req.query.path);
      if (!validation.ok) {
        res.status(400).json({ error: validation.error });
        return;
      }
      const repoPath = validation.path;

      // Serve immediately from in-memory 40-item LRU cache if present
      const cached = modelBufferCache.get(repoPath);
      if (cached) {
        modelBufferCache.delete(repoPath);
        modelBufferCache.set(repoPath, cached);
        res.setHeader('Content-Type', 'model/gltf-binary');
        res.setHeader('X-Content-Type-Options', 'nosniff');
        res.setHeader('Cache-Control', 'public, max-age=3600');
        res.send(cached);
        return;
      }

      // Construct and strictly verify upstream URL stays inside raw.githubusercontent.com repo/main/
      const targetUrl = new URL(repoPath, BLENDER_REPO_BASE);
      if (
        targetUrl.origin !== 'https://raw.githubusercontent.com' ||
        !targetUrl.pathname.startsWith('/harshgamer84-byte/roblox-story-animation-kit/main/')
      ) {
        res.status(400).json({ error: 'Resolved model URL is outside the allowed repository.' });
        return;
      }

      const upstream = await fetch(targetUrl.toString(), {
        headers: { 'User-Agent': 'BloxForge-Studio' },
        signal: AbortSignal.timeout(25_000),
      });

      if (!upstream.ok) {
        res.status(upstream.status === 404 ? 404 : 502).json({
          error:
            upstream.status === 404
              ? `Blender .glb asset not found at "${repoPath}".`
              : `GitHub asset fetch failed (HTTP ${upstream.status}).`,
        });
        return;
      }

      const contentLength = Number(upstream.headers.get('content-length') ?? 0);
      if (contentLength > MAX_MODEL_BYTES) {
        res.status(413).json({ error: 'Requested .glb asset exceeds 35 MB size limit.' });
        return;
      }

      const arrayBuffer = await upstream.arrayBuffer();
      if (arrayBuffer.byteLength === 0 || arrayBuffer.byteLength > MAX_MODEL_BYTES) {
        res.status(502).json({ error: 'Downloaded .glb asset payload was empty or oversized.' });
        return;
      }

      const buffer = Buffer.from(arrayBuffer);

      // Evict oldest entry when cache reaches 40 models
      if (modelBufferCache.size >= MAX_MODEL_CACHE_ITEMS) {
        const oldestKey = modelBufferCache.keys().next().value;
        if (oldestKey) modelBufferCache.delete(oldestKey);
      }
      modelBufferCache.set(repoPath, buffer);

      res.setHeader('Content-Type', 'model/gltf-binary');
      res.setHeader('X-Content-Type-Options', 'nosniff');
      res.setHeader('Cache-Control', 'public, max-age=3600');
      res.send(buffer);
    } catch (err) {
      res.status(502).json({
        error:
          err instanceof Error
            ? `Failed to fetch Blender .glb model: ${err.message}`
            : 'Failed to fetch Blender .glb model.',
      });
    }
  });

  // 10. Multi-Speaker AI Voiceover Generator (Gemini 3.8 TTS via v1beta audioAi)
  const ALLOWED_TTS_VOICES = ['Puck', 'Charon', 'Kore', 'Fenrir', 'Zephyr'] as const;

  app.post('/api/ai/generate-voiceover', async (req, res) => {
    try {
      if (!process.env.GEMINI_API_KEY) {
        res.status(503).json({ error: 'Gemini API key is not configured on the server.' });
        return;
      }

      const rawLines = Array.isArray(req.body?.lines) ? req.body.lines : [];
      const lines: Array<{ speaker: string; text: string; style: string }> = rawLines
        .map((item: Record<string, unknown>) => ({
          speaker: String(item?.speaker ?? 'Narrator').trim().slice(0, 32) || 'Narrator',
          text: String(item?.text ?? '').trim().slice(0, 400),
          style: String(item?.style ?? 'Dramatic cinematic Roblox storyteller').trim().slice(0, 120),
        }))
        .filter((l: { text: string }) => l.text.length > 0)
        .slice(0, 16);

      if (lines.length === 0) {
        res.status(400).json({ error: 'Provide at least one dialogue or caption line to voice.' });
        return;
      }

      const voiceMapInput =
        req.body?.voiceMap && typeof req.body.voiceMap === 'object'
          ? (req.body.voiceMap as Record<string, string>)
          : {};

      const uniqueSpeakers = Array.from(new Set(lines.map((l) => l.speaker)));
      const isMultiSpeaker = uniqueSpeakers.length >= 2;
      const model = isMultiSpeaker ? 'gemini-3.8-flash-tts' : 'gemini-3.8-flash-lite-tts';

      const speakerVoices = uniqueSpeakers.map((spk, idx) => {
        const requested = voiceMapInput[spk];
        const voice = ALLOWED_TTS_VOICES.includes(requested as (typeof ALLOWED_TTS_VOICES)[number])
          ? requested
          : ALLOWED_TTS_VOICES[idx % ALLOWED_TTS_VOICES.length];
        return { speaker: spk, voice };
      });

      const inputBlocks = lines.map((line) => ({
        type: 'text' as const,
        text: isMultiSpeaker ? `${line.speaker}: ${line.text}` : line.text,
        annotations: [
          {
            type: 'speech_metadata' as const,
            ...(isMultiSpeaker ? { speaker: line.speaker } : {}),
            style: line.style,
          },
        ],
      }));

      const ttsPromise = audioAi.interactions.create({
        model,
        input: inputBlocks as never,
        response_format: { type: 'audio' } as never,
        generation_config: {
          speech_config: isMultiSpeaker
            ? { speakers: speakerVoices }
            : [{ language: 'en-US', voice: speakerVoices[0]?.voice ?? 'Kore' }],
        } as never,
        store: false,
      });

      const interaction = await Promise.race([
        ttsPromise,
        new Promise<never>((_, reject) =>
          setTimeout(() => reject(new Error('Voiceover synthesis timed out after 25s.')), 25_000)
        ),
      ]);

      const audio = interaction.output_audio;
      if (!audio?.data) {
        res.status(502).json({ error: 'TTS model returned no audio data.' });
        return;
      }

      res.json({
        audioBase64: audio.data,
        mimeType: audio.mime_type || 'audio/wav',
        model,
        speakers: speakerVoices,
      });
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Voiceover generation failed.';
      const status = /429|RESOURCE_EXHAUSTED|quota/i.test(message) ? 429 : 502;
      res.status(status).json({ error: message });
    }
  });

  // 11. Procedural 3D Asset Forge (Prompt -> Multi-Part PBR Roblox Blueprint)
  const PROCEDURAL_PART_SCHEMA = {
    type: 'object',
    properties: {
      id: { type: 'string' },
      label: { type: 'string' },
      shape: { type: 'string', enum: ['box', 'cylinder', 'sphere', 'cone', 'torus', 'capsule'] },
      position: { type: 'array', items: { type: 'number' } },
      rotation: { type: 'array', items: { type: 'number' } },
      scale: { type: 'array', items: { type: 'number' } },
      colorHex: { type: 'string' },
      roughness: { type: 'number' },
      metalness: { type: 'number' },
      emissiveHex: { type: 'string' },
      emissiveIntensity: { type: 'number' },
    },
    required: ['label', 'shape', 'position', 'rotation', 'scale', 'colorHex', 'roughness', 'metalness'],
  };

  app.post('/api/ai/forge-3d-asset', async (req, res) => {
    const prompt = String(req.body?.prompt ?? '').trim();
    if (!prompt || prompt.length < 3) {
      res.status(400).json({ error: 'Describe the 3D Roblox asset you want to forge.' });
      return;
    }

    if (!process.env.GEMINI_API_KEY) {
      const blueprint = buildDeterministicBlueprintFromPrompt(prompt, 'ai_prompt');
      res.json({ blueprint, sourceUsed: 'fallback' });
      return;
    }

    try {
      const aiPromise = ai.interactions.create({
        model: 'gemini-helium',
        store: false,
        system_instruction:
          'You are a Roblox 3D technical artist. Design a stylized multi-part 3D asset assembled from 4 to 14 primitive parts (box, cylinder, sphere, cone, torus, capsule) pivoted so y=0 is the bottom resting on the ground, total size around 0.4–1.5 units. Use cohesive PBR colors, roughness, metalness, and emissive glow accents where fitting.',
        input: `Design a detailed 3D Roblox asset blueprint for: "${prompt.slice(0, 300)}". Return JSON only.`,
        response_format: {
          type: 'text',
          mime_type: 'application/json',
          schema: {
            type: 'object',
            properties: {
              name: { type: 'string' },
              category: {
                type: 'string',
                enum: ['Weapon', 'Gadget', 'Prop', 'Vehicle', 'Environment', 'Accessory'],
              },
              description: { type: 'string' },
              parts: { type: 'array', items: PROCEDURAL_PART_SCHEMA },
            },
            required: ['name', 'category', 'description', 'parts'],
          },
        } as never,
      });

      const interaction = await Promise.race([
        aiPromise,
        new Promise<never>((_, reject) =>
          setTimeout(() => reject(new Error('Forge AI timeout')), 9_000)
        ),
      ]);

      const parsed = extractJsonObjectFromText(interaction.output_text ?? '') as Record<
        string,
        unknown
      > | null;
      if (parsed && Array.isArray(parsed.parts) && parsed.parts.length > 0) {
        const blueprint = normalizeProceduralBlueprint(
          parsed as Partial<ProceduralAssetBlueprint>,
          'ai_prompt'
        );
        res.json({ blueprint, sourceUsed: 'ai' });
        return;
      }
      throw new Error('Malformed blueprint payload');
    } catch {
      const blueprint = buildDeterministicBlueprintFromPrompt(prompt, 'ai_prompt');
      res.json({ blueprint, sourceUsed: 'fallback' });
    }
  });

  // 12. Extract 3D Assets from Uploaded Video or Sampled Video Frames
  app.post('/api/ai/extract-video-assets', upload.single('file'), async (req, res) => {
    try {
      const hint = String(req.body?.hint ?? '').trim().slice(0, 240);
      const rawFrames: string[] = Array.isArray(req.body?.frames)
        ? req.body.frames
            .filter((f: unknown): f is string => typeof f === 'string' && f.length > 50)
            .slice(0, 4)
        : [];
      const uploadedFile = req.file;

      if (!uploadedFile && rawFrames.length === 0) {
        res.status(400).json({ error: 'Upload a short video file or capture frames to extract 3D assets.' });
        return;
      }

      if (!process.env.GEMINI_API_KEY) {
        const fallbackAssets = [
          buildDeterministicBlueprintFromPrompt(hint || 'hero glowing prop from video', 'video_extract'),
          buildDeterministicBlueprintFromPrompt('tactical scanner gadget from scene', 'video_extract'),
        ];
        res.json({
          sceneSummary: 'Extracted starter 3D asset blueprints from video reference.',
          assets: fallbackAssets,
          sourceUsed: 'fallback',
        });
        return;
      }

      const contentBlocks: Array<Record<string, unknown>> = [];
      if (rawFrames.length > 0) {
        for (const frameDataUrl of rawFrames) {
          const base64 = frameDataUrl.includes(',') ? frameDataUrl.split(',')[1] : frameDataUrl;
          contentBlocks.push({
            type: 'image',
            mime_type: 'image/jpeg',
            data: base64,
          });
        }
      } else if (uploadedFile) {
        contentBlocks.push({
          type: 'video',
          mime_type: uploadedFile.mimetype || 'video/mp4',
          data: uploadedFile.buffer.toString('base64'),
        });
      }

      contentBlocks.push({
        type: 'text',
        text: `Inspect this video/frames and extract 2 to 4 distinctive reusable 3D Roblox props, weapons, gadgets, or set pieces visible in the footage.${hint ? ` Creator focus hint: ${hint}` : ''} For each asset, output a multi-part 3D geometry blueprint (4-10 primitive parts each, resting at y=0, accurate colors and PBR material values) so it can be spawned immediately in Three.js.`,
      });

      const extractPromise = ai.interactions.create({
        model: 'gemini-helium',
        store: false,
        input: contentBlocks as never,
        response_format: {
          type: 'text',
          mime_type: 'application/json',
          schema: {
            type: 'object',
            properties: {
              sceneSummary: { type: 'string' },
              assets: {
                type: 'array',
                items: {
                  type: 'object',
                  properties: {
                    name: { type: 'string' },
                    category: {
                      type: 'string',
                      enum: ['Weapon', 'Gadget', 'Prop', 'Vehicle', 'Environment', 'Accessory'],
                    },
                    description: { type: 'string' },
                    parts: { type: 'array', items: PROCEDURAL_PART_SCHEMA },
                  },
                  required: ['name', 'category', 'description', 'parts'],
                },
              },
            },
            required: ['sceneSummary', 'assets'],
          },
        } as never,
      });

      const interaction = await Promise.race([
        extractPromise,
        new Promise<never>((_, reject) =>
          setTimeout(() => reject(new Error('Video asset extraction timeout')), 14_000)
        ),
      ]);

      const parsed = extractJsonObjectFromText(interaction.output_text ?? '') as Record<
        string,
        unknown
      > | null;
      const rawAssets = Array.isArray(parsed?.assets) ? parsed.assets : [];
      if (rawAssets.length > 0) {
        const assets = rawAssets
          .slice(0, 4)
          .map((a: unknown) =>
            normalizeProceduralBlueprint(a as Partial<ProceduralAssetBlueprint>, 'video_extract')
          );
        const summaryText =
          typeof parsed?.sceneSummary === 'string' && parsed.sceneSummary.trim()
            ? parsed.sceneSummary.trim()
            : `Extracted ${assets.length} 3D asset blueprints from video.`;
        res.json({
          sceneSummary: summaryText,
          assets,
          sourceUsed: 'ai',
        });
        return;
      }
      throw new Error('No assets extracted');
    } catch {
      const hint = String(req.body?.hint ?? '').trim();
      const assets = [
        buildDeterministicBlueprintFromPrompt(hint || 'hero relic weapon from video', 'video_extract'),
        buildDeterministicBlueprintFromPrompt('sci-fi recon drone from video', 'video_extract'),
      ];
      res.json({
        sceneSummary: 'Extracted procedural 3D asset blueprints from video reference.',
        assets,
        sourceUsed: 'fallback',
      });
    }
  });

  // 13. SSRF-Hardened External Internet 3D Asset Proxy (.glb / .gltf)
  const MAX_EXTERNAL_ASSET_BYTES = 25 * 1024 * 1024;

  async function resolveAndVerifyPublicHost(hostname: string): Promise<boolean> {
    try {
      const records = await dns.lookup(hostname, { all: true });
      if (!records || records.length === 0) return false;
      for (const rec of records) {
        if (isBlockedIpAddress(rec.address)) {
          return false;
        }
      }
      return true;
    } catch {
      return false;
    }
  }

  app.get('/api/assets/fetch-url', async (req, res) => {
    try {
      const rawUrl = typeof req.query.url === 'string' ? req.query.url : '';
      let currentUrl = rawUrl;
      let upstream: globalThis.Response | null = null;

      for (let hop = 0; hop <= 2; hop++) {
        const check = validateExternalAssetUrl(currentUrl);
        if (!check.valid || !check.normalizedUrl) {
          res.status(400).json({ error: check.error || 'Invalid asset URL.' });
          return;
        }
        const parsed = new URL(check.normalizedUrl);
        const isPublic = await resolveAndVerifyPublicHost(parsed.hostname);
        if (!isPublic) {
          res.status(403).json({ error: 'Host resolves to a restricted or unreachable IP address.' });
          return;
        }

        const resp = await fetch(parsed.toString(), {
          redirect: 'manual',
          headers: { 'User-Agent': 'BloxForge-Studio-AssetFetcher' },
          signal: AbortSignal.timeout(20_000),
        });

        if (resp.status >= 300 && resp.status < 400) {
          const location = resp.headers.get('location');
          if (!location || hop === 2) {
            res.status(400).json({ error: 'Too many redirects or invalid redirect location.' });
            return;
          }
          currentUrl = new URL(location, parsed).toString();
          continue;
        }

        upstream = resp;
        break;
      }

      if (!upstream || !upstream.ok) {
        res.status(upstream?.status === 404 ? 404 : 502).json({
          error: `Could not download 3D model from URL (HTTP ${upstream?.status ?? 502}).`,
        });
        return;
      }

      const contentLength = Number(upstream.headers.get('content-length') ?? 0);
      if (contentLength > MAX_EXTERNAL_ASSET_BYTES) {
        res.status(413).json({ error: '3D asset exceeds 25 MB limit.' });
        return;
      }

      const arrayBuffer = await upstream.arrayBuffer();
      if (arrayBuffer.byteLength === 0 || arrayBuffer.byteLength > MAX_EXTERNAL_ASSET_BYTES) {
        res.status(413).json({ error: 'Downloaded 3D asset is empty or exceeds 25 MB.' });
        return;
      }

      const buffer = Buffer.from(arrayBuffer);
      const isGlbMagic =
        buffer.length >= 4 &&
        buffer[0] === 0x67 &&
        buffer[1] === 0x6c &&
        buffer[2] === 0x54 &&
        buffer[3] === 0x46; // 'glTF'
      const trimmedStart = buffer.subarray(0, 64).toString('utf8').trimStart();
      const isGltfJson = trimmedStart.startsWith('{') && buffer.toString('utf8', 0, 512).includes('"asset"');

      if (!isGlbMagic && !isGltfJson) {
        res.status(415).json({
          error: 'URL did not return a valid binary .glb or .gltf 3D model file.',
        });
        return;
      }

      res.setHeader('Content-Type', isGlbMagic ? 'model/gltf-binary' : 'model/gltf+json');
      res.setHeader('X-Content-Type-Options', 'nosniff');
      res.setHeader('Cache-Control', 'public, max-age=1800');
      res.send(buffer);
    } catch (err) {
      res.status(502).json({
        error:
          err instanceof Error
            ? `Failed to fetch external 3D asset: ${err.message}`
            : 'Failed to fetch external 3D asset.',
      });
    }
  });

  // Health route
  app.get('/api/health', (_req, res) => {
    res.json({ ok: true, hasGeminiKey: Boolean(process.env.GEMINI_API_KEY) });
  });

  const server = http.createServer(app);

  // 10. WebSocket Bridge for Live Microphone Transcription (gemini-3.5-transcribe-live)
  const wss = new WebSocketServer({ noServer: true });

  server.on('upgrade', (request, socket, head) => {
    const pathname = new URL(request.url ?? '/', `http://${request.headers.host}`).pathname;
    if (pathname === '/ws/transcribe-live') {
      wss.handleUpgrade(request, socket, head, (ws) => {
        wss.emit('connection', ws, request);
      });
    } else {
      socket.destroy();
    }
  });

  wss.on('connection', async (clientWs: WebSocket) => {
    if (!process.env.GEMINI_API_KEY) {
      clientWs.send(
        JSON.stringify({
          error: 'GEMINI_API_KEY is missing. Configure it in Settings > Secrets for live transcription.',
        })
      );
      clientWs.close();
      return;
    }

    let session: Awaited<ReturnType<typeof liveAi.live.connect>> | null = null;

    try {
      session = await liveAi.live.connect({
        model: 'gemini-3.5-transcribe-live',
        config: {
          responseModalities: [Modality.TEXT],
          inputAudioTranscription: {
            languageCodes: [],
          },
        },
        callbacks: {
          onmessage: (message: LiveServerMessage) => {
            const content = message.serverContent as
              | {
                  interimInputTranscription?: { text?: string };
                  inputTranscription?: { text?: string };
                }
              | undefined;

            if (content?.interimInputTranscription?.text && clientWs.readyState === WebSocket.OPEN) {
              clientWs.send(
                JSON.stringify({ interimTranscript: content.interimInputTranscription.text })
              );
            }
            if (content?.inputTranscription?.text && clientWs.readyState === WebSocket.OPEN) {
              clientWs.send(JSON.stringify({ transcript: content.inputTranscription.text }));
            }
          },
          onerror: (err: unknown) => {
            if (clientWs.readyState === WebSocket.OPEN) {
              clientWs.send(
                JSON.stringify({
                  error: err instanceof Error ? err.message : 'Live transcription stream error.',
                })
              );
            }
          },
          onclose: () => {
            if (clientWs.readyState === WebSocket.OPEN) {
              clientWs.send(JSON.stringify({ closed: true }));
            }
          },
        },
      });

      if (clientWs.readyState === WebSocket.OPEN) {
        clientWs.send(JSON.stringify({ ready: true }));
      }
    } catch (err) {
      const formatted = formatGeminiError(err);
      if (clientWs.readyState === WebSocket.OPEN) {
        clientWs.send(JSON.stringify({ error: formatted.error }));
      }
      clientWs.close();
      return;
    }

    clientWs.on('message', (raw) => {
      if (!session) return;
      try {
        const parsed = JSON.parse(raw.toString()) as { audio?: string };
        if (parsed.audio) {
          session.sendRealtimeInput({
            audio: { data: parsed.audio, mimeType: 'audio/pcm;rate=16000' },
          });
        }
      } catch {
        // Ignore malformed packets
      }
    });

    clientWs.on('close', () => {
      try {
        session?.close();
      } catch {
        // Ignore close errors
      }
    });
  });

  if (isProd) {
    const distPath = path.resolve(__dirname, 'dist');
    app.use(express.static(distPath));
    app.get('*', (_req, res) => {
      res.sendFile(path.join(distPath, 'index.html'));
    });
  } else {
    const { createServer: createViteServer } = await import('vite');
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  }

  server.listen(PORT, '0.0.0.0', () => {
    console.log(`BloxForge Studio server listening on http://0.0.0.0:${PORT}`);
  });
}

startServer().catch((err) => {
  console.error('Failed to start BloxForge Studio server:', err);
  process.exit(1);
});
