import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { ManifestNotesField } from './ManifestNotesField';
import { linkSite, linksIn } from './notesLinks';

describe('links in a row\'s Notes (12-02)', () => {
  it('finds each http(s) link once, without the sentence\'s end', () => {
    const text = 'See https://www.wayfair.com/home/pdp/meridian-mruw3912.html. Also http://example.com/a, and https://www.wayfair.com/home/pdp/meridian-mruw3912.html again; ftp://x.y no.';
    expect(linksIn(text)).toEqual(['https://www.wayfair.com/home/pdp/meridian-mruw3912.html', 'http://example.com/a']);
    expect(linksIn('')).toEqual([]);
    expect(linkSite('https://www.wayfair.com/home/pdp/x.html')).toBe('wayfair.com');
  });

  it('shows the links under the notes, opening in a new tab', () => {
    render(<ManifestNotesField value="https://www.wayfair.com/home/pdp/meridian-mruw3912.html" onSave={vi.fn()} />);
    const link = screen.getByRole('link', { name: /wayfair\.com/ });
    expect(link).toHaveAttribute('href', 'https://www.wayfair.com/home/pdp/meridian-mruw3912.html');
    expect(link).toHaveAttribute('target', '_blank');
    expect(link).toHaveAttribute('rel', 'noopener noreferrer');
  });

  it('keeps the links line even with no links, so nothing moves', () => {
    render(<ManifestNotesField value="no link here" onSave={vi.fn()} />);
    expect(screen.getByTestId('notes-links')).toBeEmptyDOMElement();
  });
});
