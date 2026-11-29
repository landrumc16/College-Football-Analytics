// Prepared copy from published data: {name} placeholders filled from vars, **text** shown in bold.
export const rich = (text: string, vars: Record<string, string | number> = {}) =>
  text.replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? '')).split('**').map((t, i) => i % 2 ? <strong key={i}>{t}</strong> : t)
