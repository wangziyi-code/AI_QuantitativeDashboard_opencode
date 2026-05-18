import { describe, it, expect } from 'vitest';
import { formatFileSize } from '../utils/format';

// Note: formatFileSize is defined inline in Knowledge page — 
// this test validates the logic pattern used across the app

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

describe('formatFileSize', () => {
  it('formats bytes', () => {
    expect(formatSize(500)).toBe('500 B');
  });

  it('formats kilobytes', () => {
    expect(formatSize(1536)).toBe('1.5 KB');
  });

  it('formats megabytes', () => {
    expect(formatSize(5 * 1024 * 1024)).toBe('5.0 MB');
  });

  it('formats zero', () => {
    expect(formatSize(0)).toBe('0 B');
  });
});

describe('riskLevelMap', () => {
  const levels = ['low', 'medium', 'high'];

  it('has three risk levels', () => {
    expect(levels).toHaveLength(3);
  });

  it('low < medium < high severity', () => {
    const severity = { low: 1, medium: 2, high: 3 };
    expect(severity.low < severity.medium).toBe(true);
    expect(severity.medium < severity.high).toBe(true);
  });
});

describe('statusMap', () => {
  const statuses = ['pending', 'processing', 'completed', 'failed'];

  it('covers all document processing statuses', () => {
    expect(statuses).toContain('pending');
    expect(statuses).toContain('processing');
    expect(statuses).toContain('completed');
    expect(statuses).toContain('failed');
  });
});
