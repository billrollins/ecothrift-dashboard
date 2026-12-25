/**
 * The standard ThriftBucks example (rulebook V12, owner 2026-11-20: "a TOTALLY understandable ... STUPID easy
 * explanation (this needs to be very consistent across the app)"). One normal item: retail, our tag, the ThriftBucks it
 * carries, then the member's two choices and the non-member's price. Every surface that explains ThriftBucks uses
 * EXAMPLE's numbers and words; change them only in the rulebook first.
 *
 * The two choices read across as a contrast, row for row (owner 2026-11-20: "Full > Half, 20 > 10, next visit >
 * today"): value, amount, when.
 *
 * Laid out as a store sign, in the order it happens (critic cycle 2026-11-20, the AI panel): the tag; the V12 sentence
 * over a growth strip that SHOWS it (even growth, from half height to full, as 5% grows to 10%; since 2026-12-24, rulebook
 * P3); two equal boxes with "or" between them; the non-member as a third row. Static, so the same design prints as the
 * poster and the register's sheet and serves as the scanner's info sheet.
 *
 * Shown in a window over the page (fixed, so nothing on the page moves): the × button, a tap outside, or Escape closes
 * it. It opens with no animation.
 */
import { useEffect, useRef } from 'react'
import { createPortal } from 'react-dom'
import './ThriftBucksExample.css'
import { Tag } from './Tag'

/** The standard example (rulebook V12). The instant choice is half the ThriftBucks' value (B1). */
export const EXAMPLE = {
  retail: 200,
  tag: 100,
  bucks: 10, // the most an item carries: 10% of its Price (P3)
  today: 95, // tag - bucks / 2
} as const

/** The growth strip: thin bars, so they read as steady growth, from half height (5%) to full (10%); the last bar is
 *  today's. No day or amount on them: a daily rate is never printed (P8). */
const GROW = Array.from({ length: 30 }, (_, i) => Math.round(50 + (50 * i) / 29))

/** Owner 2026-11-20 (round 8 screens): ".00" only at the top (retail, our tag); whole numbers everywhere else read
 *  easier ("$100", "10 ThriftBucks"). Never a "$" next to ThriftBucks. */
const money = (n: number) => `$${n.toFixed(2)}`
const whole = (n: number) => `$${n}`

/**
 * The example itself, without the window: the same content wherever ThriftBucks are explained (the home's Example
 * window, the scanner's "What is Thrift+?" sheet), so the two can never drift apart. `joinHref` adds "Join Thrift+ free"
 * (non-members only).
 */
export function ThriftBucksExampleBody({ joinHref, headingId = 'tbx-h' }: { joinHref?: string; headingId?: string }) {
  return (
    <>
    <h2 id={headingId} className="disp">
      <span>Example ·</span> A normal item
    </h2>
    <div className="tbx-item">
      <div>
        <span className="tbx-k">Retail</span>
        <s aria-label={`Retail ${money(EXAMPLE.retail)}, struck`}>
          <Tag price={EXAMPLE.retail} className="tag-was" />
        </s>
      </div>
      <div>
        <span className="tbx-k">Our tag</span>
        <Tag price={EXAMPLE.tag} />
      </div>
    </div>
    <p className="tbx-carry">Most items carry ThriftBucks: 5% of the Price on day one, growing to 10% over 30 days.</p>
    <div className="tbx-bars" aria-hidden="true">
      {GROW.map((h, i) => (
        <i key={i} className={i === GROW.length - 1 ? 'now' : undefined} style={{ height: `${h}%` }} />
      ))}
    </div>
    <p className="tbx-now">
      Today this item has
      <b className="tn">{EXAMPLE.bucks} ThriftBucks</b>
    </p>
    <div className="tbx-two">
      <div>
        <small>Keep them</small>
        <b className="tn">
          <span>Pay</span> {whole(EXAMPLE.tag)}
        </b>
        <span className="tbx-when">today</span>
        <strong className="tn">{EXAMPLE.bucks} ThriftBucks</strong>
        <span>off next visit</span>
        <em>Full value</em>
      </div>
      <i className="tbx-or" aria-hidden="true">
        or
      </i>
      <div>
        <small>Use them</small>
        <b className="tn">
          <span>Pay</span> {whole(EXAMPLE.today)}
        </b>
        <span className="tbx-when">{whole(EXAMPLE.tag - EXAMPLE.today)} off today</span>
        <strong className="none">No ThriftBucks</strong>
        <span>off next visit</span>
        <em>Half value</em>
      </div>
    </div>
    <p className="tbx-non">
      <b>Non-member:</b> pays <b className="tn">{whole(EXAMPLE.tag)}</b>. All sales final.
    </p>
    {joinHref ? (
      <a className="btn tbx-join" href={joinHref}>
        Join Thrift+ free
      </a>
    ) : null}
    </>
  )
}

export function ThriftBucksExample({ onClose, joinHref }: { onClose: () => void; joinHref?: string }) {
  const box = useRef<HTMLDivElement>(null)
  useEffect(() => {
    box.current?.focus()
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [onClose])
  return createPortal(
    <div className="tbx-back" onClick={onClose}>
      <div ref={box} tabIndex={-1} className="tbx" role="dialog" aria-modal="true" aria-labelledby="tbx-h" onClick={(e) => e.stopPropagation()}>
        <button type="button" className="tbx-x" aria-label="Close" onClick={onClose}>
          ×
        </button>
        <ThriftBucksExampleBody joinHref={joinHref} />
      </div>
    </div>,
    document.body,
  )
}
