/** 公开版内容档位：只保留普通（SFW）。 */

export interface TierOpt {
  value: string
  label: string
}

export const TIERS: TierOpt[] = [
  { value: 'sfw', label: '普通' },
]

/** 内容级别只保留普通档。 */

export function tierLabel(t: string): string {
  return TIERS.find(x => x.value === t)?.label || '常规'
}
