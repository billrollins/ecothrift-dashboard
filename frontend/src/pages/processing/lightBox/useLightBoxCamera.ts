import { useCallback, useEffect, useRef, useState } from 'react';
import { videoFrameToJpeg } from '../../../components/photos/photoFile';
import { cameraSupported, loadDetector } from '../../thriftplus/scanner/useQrCamera';

/** starting: asking for the camera. live: showing and reading codes. none: no camera here. blocked: not allowed. */
export type LightBoxCameraStatus = 'starting' | 'live' | 'none' | 'blocked';

/** The photo is the camera's own frame, so ask for a big one: the server keeps 2,048 px on the long side. */
const SIZE = { width: { ideal: 2560 }, height: { ideal: 1440 } };
/** Codes are looked for this often. A phone's built-in reader takes a few milliseconds a frame. */
const READ_EVERY_MS = 160;
/** The WebAssembly reader gets the frame scaled to this width: a UPC a quarter of the frame wide still reads. */
const READ_MAX_PX = 1600;

/**
 * The light box camera: the back camera live in a `<video>`, every product barcode and QR in view reported as it is
 * read while `reading()` says so (V2: only while Hold to scan is held), and `takePhoto()` for the frame on screen.
 * The camera stops the moment the page is hidden or left.
 */
export function useLightBoxCamera({ onCode, reading }: { onCode: (code: string) => void; reading?: () => boolean }) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const onCodeRef = useRef(onCode);
  const readingRef = useRef(reading);
  readingRef.current = reading;
  const [status, setStatus] = useState<LightBoxCameraStatus>('starting');
  const [attempt, setAttempt] = useState(0);
  onCodeRef.current = onCode;

  useEffect(() => {
    let cancelled = false;
    let timer: number | null = null;
    const stop = () => {
      if (timer != null) window.clearTimeout(timer);
      timer = null;
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
      if (videoRef.current) videoRef.current.srcObject = null;
    };
    const start = async () => {
      setStatus('starting');
      if (!cameraSupported()) {
        setStatus('none');
        return;
      }
      try {
        const loading = loadDetector().catch(() => null);
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: false,
          video: { facingMode: { ideal: 'environment' }, ...SIZE },
        });
        if (cancelled || document.visibilityState === 'hidden') {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }
        streamRef.current = stream;
        try {
          await stream.getVideoTracks()[0]?.applyConstraints({ advanced: [{ focusMode: 'continuous' } as MediaTrackConstraintSet] });
        } catch {
          // Not every camera takes focus hints.
        }
        const video = videoRef.current;
        if (!video) return;
        video.srcObject = stream;
        video.muted = true;
        video.setAttribute('playsinline', 'true');
        await video.play().catch(() => undefined);
        if (cancelled) return;
        setStatus('live');

        const loaded = await loading;
        if (!loaded || cancelled) return;
        const canvas = document.createElement('canvas');
        const ctx = canvas.getContext('2d', { willReadFrequently: true });
        const read = async () => {
          if (cancelled) return;
          try {
            if (readingRef.current?.() !== false && video.readyState >= 2 && video.videoWidth > 0) {
              let source: HTMLVideoElement | ImageData = video;
              if (loaded.kind === 'wasm' && ctx) {
                const scale = Math.min(1, READ_MAX_PX / video.videoWidth);
                canvas.width = Math.round(video.videoWidth * scale);
                canvas.height = Math.round(video.videoHeight * scale);
                ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
                source = ctx.getImageData(0, 0, canvas.width, canvas.height);
              }
              const found = await loaded.detector.detect(source);
              if (!cancelled) for (const code of found) if (code.rawValue) onCodeRef.current(code.rawValue);
            }
          } catch {
            // A bad frame; keep going.
          }
          if (!cancelled) timer = window.setTimeout(read, READ_EVERY_MS);
        };
        void read();
      } catch (error) {
        if (cancelled) return;
        const name = (error as { name?: string } | null)?.name ?? '';
        setStatus(name === 'NotAllowedError' || name === 'SecurityError' ? 'blocked' : 'none');
      }
    };
    const onVisibility = () => {
      if (document.visibilityState === 'hidden') stop();
      else if (!streamRef.current) void start();
    };
    void start();
    document.addEventListener('visibilitychange', onVisibility);
    window.addEventListener('pagehide', stop);
    return () => {
      cancelled = true;
      document.removeEventListener('visibilitychange', onVisibility);
      window.removeEventListener('pagehide', stop);
      stop();
    };
  }, [attempt]);

  /** The frame on screen as a JPEG, or null when the camera has no picture yet. */
  const takePhoto = useCallback(async (): Promise<Blob | null> => {
    const video = videoRef.current;
    if (!video || !video.videoWidth) return null;
    try {
      return await videoFrameToJpeg(video);
    } catch {
      return null;
    }
  }, []);

  const restart = useCallback(() => setAttempt((n) => n + 1), []);

  return { videoRef, status, takePhoto, restart };
}
