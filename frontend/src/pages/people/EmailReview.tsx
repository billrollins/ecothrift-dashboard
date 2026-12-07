import {
  Alert,
  Box,
  Button,
  Checkbox,
  Chip,
  Dialog,
  Drawer,
  FormControlLabel,
  IconButton,
  Link,
  Switch,
  TextField,
  Typography,
  useMediaQuery,
  useTheme,
  type Theme,
} from '@mui/material';
import AttachFileIcon from '@mui/icons-material/AttachFile';
import SmsOutlined from '@mui/icons-material/SmsOutlined';
import { useSnackbar } from 'notistack';
import { useState } from 'react';
import type { EmailChoice, EmailDraft, EmailPreview, TextChoice, TextDraft } from '../../api/hiring.api';
import { ccTokens } from '../../theme';
import { EmailEditor } from './EmailEditor';
import { fillTemplate, isEdited, textStats, typedOver } from './emailTemplate';
import { errorText } from './peopleUi';
import { IconClose as CloseIcon, IconOpenExternal as OpenInNewIcon } from '../../icons/ecoIcons';

/**
 * The email itself, to read and edit: who it goes to, where the words come from, the subject and the message with
 * Dash's values as chips. Edits are for this one email; the template stays as it is.
 */
export function EmailCompose({
  draft,
  onChange,
}: {
  draft: EmailDraft;
  onChange: (words: { subject: string; body: string }) => void;
}) {
  const [words, setWords] = useState({ subject: draft.subject, body: draft.body });
  const [resetKey, setResetKey] = useState(0);
  const edited = isEdited(draft, words.subject, words.body);
  const over = typedOver(draft, words.subject, words.body);
  const update = (next: { subject: string; body: string }) => {
    setWords(next);
    onChange(next);
  };
  const row = (label: string, value: React.ReactNode) => (
    <Box sx={{ display: 'flex', gap: 1, py: 0.25, alignItems: 'baseline', flexWrap: 'wrap' }}>
      <Typography variant="body2" sx={{ color: ccTokens.ink3, width: 92, flexShrink: 0 }}>
        {label}
      </Typography>
      <Box sx={{ flex: 1, minWidth: 0, fontSize: 14, wordBreak: 'break-word' }}>{value}</Box>
    </Box>
  );

  return (
    <Box>
      <Box sx={{ mb: 1.5 }}>
        {row('To', draft.to.length ? draft.to.join(', ') : <i>no email address on file</i>)}
        {row('From', draft.from)}
        {row(
          'Words from',
          draft.ai ? (
            draft.source
          ) : (
            <>
              {draft.source}.{' '}
              <Link href={`/people/emails?key=${encodeURIComponent(draft.key)}`} target="_blank" rel="noopener" sx={{ whiteSpace: 'nowrap' }}>
                Edit the template
                <OpenInNewIcon sx={{ fontSize: 13, ml: 0.25, verticalAlign: '-2px' }} />
              </Link>
            </>
          ),
        )}
        {draft.attachments.length > 0 &&
          row(
            'Attached',
            <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
              {draft.attachments.map((name) => (
                <Chip key={name} size="small" icon={<AttachFileIcon />} label={name} />
              ))}
            </Box>,
          )}
      </Box>
      {draft.practice && (
        <Alert severity="info" sx={{ mb: 1.5 }}>
          Practice run: the subject starts with [Practice] and a first line says it is a practice.
        </Alert>
      )}
      {/* The chip legend only where Dash fills values in (an AI draft has none). */}
      {Object.keys(draft.values).length > 0 && (
      <Box sx={{ display: 'flex', gap: 1.5, flexWrap: 'wrap', alignItems: 'center', mb: 1.5, fontSize: 12, color: ccTokens.ink2 }}>
        <span>
          <span className="ef-chip ef-swatch">Dana</span> filled in by Dash (tap to type over)
        </span>
        <span>
          <span className="ef-typed ef-swatch">Dana B.</span> typed over: no longer from Dash
        </span>
      </Box>
      )}
      <EmailEditor
        label="Subject"
        template={draft.subject}
        values={draft.values}
        fields={draft.fields}
        singleLine
        resetKey={resetKey}
        onChange={(subject) => update({ ...words, subject })}
      />
      <Box sx={{ mt: 1.5 }}>
        <EmailEditor
          label="Message"
          template={draft.body}
          values={draft.values}
          fields={draft.fields}
          resetKey={resetKey}
          onChange={(body) => update({ ...words, body })}
        />
      </Box>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap', mt: 1, minHeight: 32 }}>
        {edited ? (
          <>
            <Chip size="small" label="Edited for this email only" sx={{ bgcolor: ccTokens.warnTint, color: ccTokens.warnText, fontWeight: 700 }} />
            {over.length > 0 && (
              <Typography variant="caption" sx={{ color: ccTokens.warnText }}>
                No longer from Dash: {over.map((name) => draft.fields[name] ?? name).join(', ')}
              </Typography>
            )}
            <Button
              size="small"
              onClick={() => {
                setResetKey((k) => k + 1);
                update({ subject: draft.subject, body: draft.body });
              }}
            >
              Undo all changes
            </Button>
          </>
        ) : (
          <Typography variant="caption" color="text.secondary">
            {draft.saved
              ? 'The saved words, as they will go out.'
              : draft.ai
                ? 'The AI’s words, as they will go out.'
                : 'The template’s words, as they will go out.'}
          </Typography>
        )}
      </Box>
    </Box>
  );
}

export interface NoteLine {
  key: string;
  /** The flag it answers ("Asks $22 (starts at $15)"); '' for a line staff added. */
  label: string;
  text: string;
  on: boolean;
}

/** The lines that go in the email: ticked, with words. */
export function chosenNotes(heading: string, lines: NoteLine[]): { heading: string; items: string[] } {
  return { heading: heading.trim(), items: lines.filter((l) => l.on && l.text.trim()).map((l) => l.text.trim()) };
}

/**
 * The invite's call-outs (Dash #184): one ready paragraph per flag on this application, under a heading, above the
 * interview button. Untick one to leave it out, edit its words, or add a line of your own.
 */
export function CallOutSection({
  heading,
  lines,
  onHeading,
  onLines,
}: {
  heading: string;
  lines: NoteLine[];
  onHeading: (heading: string) => void;
  onLines: (lines: NoteLine[]) => void;
}) {
  const set = (key: string, change: Partial<NoteLine>) => onLines(lines.map((l) => (l.key === key ? { ...l, ...change } : l)));
  return (
    <Box data-testid="call-outs" sx={{ mt: 2.5, pt: 2, borderTop: `1px solid ${ccTokens.line}` }}>
      <Typography fontWeight={700}>Things to call out</Typography>
      <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1.5 }}>
        Goes in above the interview button.
      </Typography>
      {lines.length > 0 && (
        <TextField size="small" label="Heading" value={heading} onChange={(e) => onHeading(e.target.value)} fullWidth sx={{ mb: 1.5, bgcolor: '#fff' }} />
      )}
      {lines.map((line) => (
        <Box key={line.key} sx={{ display: 'flex', gap: 0.5, alignItems: 'flex-start', mb: 1.25 }}>
          {line.label ? (
            <Checkbox
              checked={line.on}
              onChange={(e) => set(line.key, { on: e.target.checked })}
              inputProps={{ 'aria-label': `Include: ${line.label}` }}
              sx={{ mt: 0.25 }}
            />
          ) : (
            <IconButton aria-label="Remove this line" onClick={() => onLines(lines.filter((l) => l.key !== line.key))} sx={{ mt: 0.25 }}>
              <CloseIcon fontSize="small" />
            </IconButton>
          )}
          <Box sx={{ flex: 1, minWidth: 0 }}>
            {line.label && (
              <Typography variant="caption" sx={{ fontWeight: 700, color: line.on ? ccTokens.warnText : ccTokens.ink3 }}>
                {line.label}
              </Typography>
            )}
            <TextField
              size="small"
              value={line.text}
              onChange={(e) => set(line.key, { text: e.target.value })}
              disabled={!line.on}
              placeholder={line.label ? undefined : 'Your words'}
              multiline
              minRows={2}
              fullWidth
              sx={{ bgcolor: '#fff', mt: line.label ? 0.25 : 0 }}
            />
          </Box>
        </Box>
      ))}
      <Button
        size="small"
        onClick={() => onLines([...lines, { key: `own-${Date.now()}-${lines.length}`, label: '', text: '', on: true }])}
      >
        + Add a line
      </Button>
    </Box>
  );
}

/** The text that goes with the email (Phase 6): read it, edit it, or send no text this time. */
export function TextSection({
  draft,
  on,
  onToggle,
  onChange,
}: {
  draft: TextDraft;
  on: boolean;
  onToggle: (on: boolean) => void;
  onChange: (words: string) => void;
}) {
  const [words, setWords] = useState(draft.template);
  const stats = textStats(fillTemplate(words, draft.values));
  const over = stats.length > draft.max;
  return (
    <Box sx={{ mt: 3, pt: 2, borderTop: `1px solid ${ccTokens.line}` }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
        <SmsOutlined sx={{ fontSize: 20, color: ccTokens.ink2 }} />
        <Typography fontWeight={700}>Text message</Typography>
        <Typography variant="body2" color="text.secondary">
          to {draft.to || 'no mobile number'}
        </Typography>
        <Box sx={{ flex: 1 }} />
        {draft.allowed && (
          <FormControlLabel
            control={<Switch checked={on} onChange={(e) => onToggle(e.target.checked)} />}
            label={on ? 'Text them too' : 'No text this time'}
            sx={{ mr: 0 }}
          />
        )}
      </Box>
      {draft.note && (
        <Alert severity={draft.allowed ? 'info' : 'warning'} variant="outlined" sx={{ mt: 1, mb: 1.5, bgcolor: '#fff' }}>
          {draft.note}
        </Alert>
      )}
      {draft.allowed && on && (
        <>
          <EmailEditor
            label="The text"
            template={draft.template}
            values={draft.values}
            fields={draft.fields}
            short
            onChange={(next) => {
              setWords(next);
              onChange(next);
            }}
          />
          <Typography variant="caption" sx={{ display: 'block', mt: 0.5, color: over ? ccTokens.badText : ccTokens.ink3 }}>
            {stats.length} characters · {stats.parts === 1 ? 'one text' : `${stats.parts} texts`}
            {over ? ` · keep it under ${draft.max}` : ''}
            {!stats.plain ? ' · an emoji or curly quote makes each text shorter' : ''}
          </Typography>
        </>
      )}
    </Box>
  );
}

export interface ReviewRun<T> {
  /** What the button does ("Book the interview"). */
  title: string;
  /** The action as a dry run: the email it would send (nothing saved or sent). */
  preview: () => Promise<{ data: EmailPreview }>;
  /** The action for real, with the email choice (and the text choice, when a text goes with it). */
  commit: (email?: EmailChoice, text?: TextChoice) => Promise<T>;
  /** "Book and send". Default "Send". */
  sendLabel?: string;
  /** "Book without emailing". Shown when the server allows it. */
  skipLabel?: string;
  /** Save draft (Dash #250): keep the words (and the text, '' for none) on the application to send later. The
   * review then closes as on Cancel (nothing sent); the caller says it was saved. */
  saveDraft?: (email: { subject: string; body: string }, text: string) => Promise<void>;
}

function ReviewPanel({
  run,
  draft,
  text,
  onDone,
  onCancel,
}: {
  run: ReviewRun<unknown>;
  draft: EmailDraft;
  text: TextDraft | null;
  onDone: (result: unknown) => void;
  onCancel: () => void;
}) {
  const theme = useTheme();
  const phone = useMediaQuery(theme.breakpoints.down('md'));
  const { enqueueSnackbar } = useSnackbar();
  const [words, setWords] = useState({ subject: draft.subject, body: draft.body });
  const [textWords, setTextWords] = useState(text?.template ?? '');
  const [textOn, setTextOn] = useState(true);
  const [noteHeading, setNoteHeading] = useState(draft.notes?.heading ?? '');
  const [noteLines, setNoteLines] = useState<NoteLine[]>(
    () => draft.notes?.items.map((item) => ({ key: item.key, label: item.label, text: item.text, on: true })) ?? [],
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const noAddress = draft.to.length === 0;

  async function go(email: EmailChoice) {
    if ('body' in email && (!email.subject.trim() || !email.body.trim())) {
      setError('The email needs a subject and a message.');
      return;
    }
    let textChoice: TextChoice | undefined;
    if (text?.allowed) {
      if (textOn && textStats(fillTemplate(textWords, text.values)).length > text.max) {
        setError(`The text is over ${text.max} characters. Shorten it, or switch the text off.`);
        return;
      }
      textChoice = textOn ? { body: textWords } : { skip: true };
    }
    setBusy(true);
    setError('');
    try {
      onDone(await run.commit(email, textChoice));
    } catch (err) {
      setError(errorText(err, 'That did not work. Nothing was sent.'));
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    if (!words.subject.trim() || !words.body.trim()) {
      setError('The email needs a subject and a message.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      await run.saveDraft!(words, text && textOn ? textWords : '');
      onCancel();
    } catch (err) {
      setError(errorText(err, 'Could not save the draft.'));
    } finally {
      setBusy(false);
    }
  }

  async function copyWords() {
    try {
      await navigator.clipboard.writeText(fillTemplate(words.body, draft.values));
      enqueueSnackbar('The message is copied. Paste it in a text.', { variant: 'success' });
    } catch {
      enqueueSnackbar('Could not copy.', { variant: 'error' });
    }
  }

  const skipLabel = run.skipLabel ?? 'Do it without emailing';
  const body = (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%', bgcolor: ccTokens.bg }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 2, py: 1.25, bgcolor: '#fff', borderBottom: `1px solid ${ccTokens.line}` }}>
        <Box sx={{ flex: 1, minWidth: 0 }}>
          <Typography fontWeight={700} noWrap sx={{ fontSize: 17 }}>
            {run.title}
          </Typography>
          <Typography variant="caption" color="text.secondary">
            Read the email first: {draft.label}
          </Typography>
        </Box>
        <IconButton aria-label="Cancel" onClick={onCancel} disabled={busy} sx={{ width: 44, height: 44 }}>
          <CloseIcon />
        </IconButton>
      </Box>
      <Box sx={{ flex: 1, overflowY: 'auto', p: 2 }}>
        {noAddress && (
          <Alert severity="warning" sx={{ mb: 1.5 }}>
            No email address on file, so this goes without an email. Copy the words to text them.
          </Alert>
        )}
        <EmailCompose draft={draft} onChange={setWords} />
        {draft.notes && !noAddress && (
          <CallOutSection heading={noteHeading} lines={noteLines} onHeading={setNoteHeading} onLines={setNoteLines} />
        )}
        {text && <TextSection draft={text} on={textOn} onToggle={setTextOn} onChange={setTextWords} />}
        {error && (
          <Alert severity="error" sx={{ mt: 1.5 }}>
            {error}
          </Alert>
        )}
      </Box>
      <Box
        sx={{
          display: 'flex', gap: 1, flexWrap: 'wrap', p: 1.5, pb: 'calc(12px + env(safe-area-inset-bottom))', bgcolor: '#fff',
          borderTop: `1px solid ${ccTokens.line}`, '& .MuiButton-root': { minHeight: 44, flex: phone ? '1 1 auto' : undefined },
        }}
      >
        {noAddress ? (
          <>
            <Button variant="outlined" onClick={copyWords} disabled={busy}>
              Copy the message
            </Button>
            <Button variant="contained" onClick={() => go({ skip: true })} disabled={busy}>
              {skipLabel}
            </Button>
          </>
        ) : (
          <>
            <Button
              variant="contained"
              onClick={() => go(draft.notes ? { ...words, notes: chosenNotes(noteHeading, noteLines) } : words)}
              disabled={busy}
            >
              {run.sendLabel ?? 'Send'}
            </Button>
            {draft.skip_allowed && (
              <Button variant="outlined" onClick={() => go({ skip: true })} disabled={busy}>
                {skipLabel}
              </Button>
            )}
          </>
        )}
        {run.saveDraft && (
          <Button variant="outlined" onClick={() => void save()} disabled={busy}>
            Save draft
          </Button>
        )}
        <Button color="inherit" onClick={onCancel} disabled={busy}>
          Cancel
        </Button>
      </Box>
    </Box>
  );

  // Above any dialog it was opened from (Pick a time, Make offer, Start onboarding): a side panel sits below
  // dialogs by default, which would leave it behind their backdrop.
  const above = { zIndex: (t: Theme) => t.zIndex.modal + 2 };
  return phone ? (
    <Dialog open fullScreen onClose={busy ? undefined : onCancel} sx={above}>
      {body}
    </Dialog>
  ) : (
    <Drawer
      anchor="right"
      open
      onClose={busy ? undefined : onCancel}
      sx={above}
      PaperProps={{ sx: { width: 'min(720px, 100vw)' } }}
    >
      {body}
    </Drawer>
  );
}

/**
 * Review before send. ``review(run)`` asks the server what the email would be (a dry run), shows it to read and
 * edit, and resolves with the action's result once sent or done without emailing, or null on Cancel (nothing done).
 * Render ``dialog`` in the component.
 */
export function useEmailReview() {
  const [open, setOpen] = useState<{
    run: ReviewRun<unknown>;
    draft: EmailDraft;
    text: TextDraft | null;
    resolve: (v: unknown) => void;
  } | null>(null);

  async function review<T>(run: ReviewRun<T>): Promise<T | null> {
    const { data } = await run.preview(); // a refusal (time taken, no email…) goes to the caller
    if (!data.email) return run.commit(undefined);
    return new Promise<T | null>((resolve) =>
      setOpen({
        run: run as ReviewRun<unknown>,
        draft: data.email!,
        text: data.text ?? null,
        resolve: resolve as (v: unknown) => void,
      }),
    );
  }

  const dialog = open ? (
    <ReviewPanel
      run={open.run}
      draft={open.draft}
      text={open.text}
      onDone={(result) => {
        open.resolve(result);
        setOpen(null);
      }}
      onCancel={() => {
        open.resolve(null);
        setOpen(null);
      }}
    />
  ) : null;

  return { review, dialog };
}
