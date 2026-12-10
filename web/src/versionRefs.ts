export interface VersionRef { key: string; version: number; digest: string }

export function versionRefs(evidence: string): VersionRef[] {
  const lines = new Set(evidence.split(/\r?\n/).map(line => line.trim()))
  return [...lines].flatMap(line => {
    const match = /^([A-Za-z0-9][A-Za-z0-9._-]{0,79})@([1-9]\d*)#([a-f0-9]{64})$/.exec(line)
    return match ? [{ key: match[1], version: Number(match[2]), digest: match[3] }] : []
  })
}
