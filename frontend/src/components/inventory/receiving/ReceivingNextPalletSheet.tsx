import { useEffect, useRef, useState } from 'react';
import { Box, Button, ButtonBase, Drawer, Typography } from '@mui/material';
import QrCodeScanner from '@mui/icons-material/QrCodeScanner';

import type { TruckPalletDTO } from '../../../api/truckPallets.api';
import { useQrCamera } from '../../../pages/thriftplus/scanner/useQrCamera';
import { codeForScan, isNumberedPalletTag, isPalletLabelFormat, nextPalletChoices } from './nextPallet';
import { rcvBorder, rcvText } from './receivingTheme';

interface Props {
  open: boolean;
  /** The receiving pallet number this one becomes (received so far + 1). */
  palletNumber: number;
  ledgerPallets: TruckPalletDTO[] | undefined;
  onClose: () => void;
  /** A manifest code (picked or scanned) or a label we did not know; '' = no label. */
  onChoose: (code: string) => void;
}

/** Fixed size, so starting the camera never moves the list below it. */
const CAMERA_HEIGHT = 200;

/**
 * Next pallet when the manifest names its pallets: scan the label or pick the pallet # (Dash Update #281 phase 2).
 * The camera starts on a tap, never by itself.
 */
export function ReceivingNextPalletSheet({ open, palletNumber, ledgerPallets, onClose, onChoose }: Props) {
  const [scanning, setScanning] = useState(false);
  const choices = nextPalletChoices(ledgerPallets);
  /** One choice per opening: a label read twice in a row must not add two pallets. */
  const chosen = useRef(false);
  useEffect(() => {
    if (open) chosen.current = false;
  }, [open]);

  const close = () => {
    setScanning(false);
    onClose();
  };
  const choose = (code: string) => {
    if (chosen.current) return;
    chosen.current = true;
    setScanning(false);
    onChoose(code);
  };

  const camera = useQrCamera({
    enabled: open && scanning,
    paused: false,
    onDecode: (raw, format) => {
      // The camera hook also reads product barcodes (UPC, EAN); a pallet is covered in them. Labels are QR or Code 128.
      if (!isPalletLabelFormat(format)) return;
      // Our own numbered pallet tag (#3, a QR; Dash Update #282) means the pallet has no manifest label.
      if (isNumberedPalletTag(raw)) return choose('');
      const code = codeForScan(ledgerPallets, raw);
      if (code) choose(code);
    },
  });

  return (
    <Drawer
      anchor="bottom"
      open={open}
      onClose={close}
      PaperProps={{ sx: { borderTopLeftRadius: 16, borderTopRightRadius: 16, maxHeight: '88vh' } }}
    >
      <Box sx={{ p: 2, pb: 3 }} data-testid="receiving-next-pallet-sheet">
        <Typography sx={{ fontSize: 18, fontWeight: 800, mb: 1.5 }}>Pallet {palletNumber}</Typography>
        <ButtonBase
          onClick={() => (scanning ? camera.wake() : setScanning(true))}
          aria-label="Scan pallet label"
          sx={{
            width: '100%',
            height: CAMERA_HEIGHT,
            borderRadius: '12px',
            overflow: 'hidden',
            position: 'relative',
            bgcolor: '#0b1210',
            color: '#fff',
          }}
        >
          <Box
            component="video"
            ref={camera.videoRef}
            muted
            playsInline
            autoPlay
            sx={{
              position: 'absolute',
              inset: 0,
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              visibility: scanning && camera.status === 'live' ? 'visible' : 'hidden',
              transform: camera.zoom && camera.zoom.digital > 1 ? `scale(${camera.zoom.digital})` : undefined,
            }}
          />
          {!(scanning && camera.status === 'live') ? (
            <Box sx={{ position: 'relative', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 1 }}>
              <QrCodeScanner sx={{ fontSize: 40 }} />
              <Typography sx={{ fontSize: 15, fontWeight: 700 }}>
                {!scanning || camera.status === 'starting' || camera.status === 'off'
                  ? 'Scan label'
                  : camera.error || 'Tap to start the camera'}
              </Typography>
            </Box>
          ) : null}
        </ButtonBase>
        {choices.length > 0 ? (
          <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: 1, mt: 1.5 }}>
            {choices.map((p) => (
              <Button
                key={p.number}
                variant="outlined"
                onClick={() => choose(p.code)}
                sx={{
                  minHeight: 52,
                  borderRadius: '10px',
                  borderColor: rcvBorder.input,
                  color: rcvText.body,
                  fontWeight: 800,
                  fontFamily: "'DM Mono', ui-monospace, monospace",
                  textTransform: 'none',
                }}
              >
                {p.label}
              </Button>
            ))}
          </Box>
        ) : null}
        <Button fullWidth onClick={() => choose('')} sx={{ mt: 1.5, minHeight: 48, fontWeight: 700 }}>
          No label: Pallet {palletNumber}
        </Button>
      </Box>
    </Drawer>
  );
}
