import thriftPlusGuest from '../../pages/admin/settings/receiptSamples/thriftplus_guest.json';
import thriftPlusMember from '../../pages/admin/settings/receiptSamples/thriftplus_member.json';

/** The two test receipts (owner 2026-10-16: member and non-member only): the print server's samples (printserver/fixtures). */
export const RECEIPT_SAMPLES: { label: string; data: Record<string, unknown> }[] = [
  { label: 'Member receipt', data: thriftPlusMember },
  { label: 'Non-member receipt', data: thriftPlusGuest },
];
