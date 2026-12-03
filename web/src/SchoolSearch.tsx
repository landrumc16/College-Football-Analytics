import { titleCase } from './titleCase'
import { useId, useLayoutEffect, useRef, useState } from 'react'
import { exactSchool, rankSchools } from './schoolSearch'
import './school-search.css'

type Props = {
  label: string                       // visible label; also the accessible name tests and screen readers use
  schools: string[]
  value: string                       // the selected school ('' = none)
  onChange: (school: string) => void
  placeholder?: string
  commitOnExactMatch?: boolean        // pickers that confirm with a separate button (Favorites) select on an exact typed name
  className?: string
  onAsk?: (question: string) => void  // the site search also takes questions for the Structured Football Analyst
}

const ASK = '\u0000ask'

/** Accessible combobox for choosing one school: type, see ranked suggestions, pick by touch, Enter or arrows. */
export default function SchoolSearch({ label: suppliedLabel, schools, value, onChange, placeholder = 'Search for a school...', commitOnExactMatch = false, className, onAsk }: Props) {
  const label = titleCase(suppliedLabel)
  const id = useId()
  const input = useRef<HTMLInputElement>(null)
  const [editing, setEditing] = useState(false)
  const [query, setQuery] = useState('')
  const [active, setActive] = useState(0)
  const matches = editing ? rankSchools(query, schools) : []
  const listId = `${id}-list`
  // Confirm-later pickers (Favorites): an exact typed name is the selection, so close the list and uncover the confirm button.
  const exactHit = commitOnExactMatch && editing ? exactSchool(query, schools) : null
  // A question (several words or a question mark) can go to the Analyst; it is listed after any school matches.
  const askable = !!onAsk && editing && (query.trim().split(/\s+/).length >= 3 || query.includes('?'))
  const options = askable ? [...matches, ASK] : matches
  const open = editing && query.trim() !== '' && !exactHit
  // After a choice focus stays in the field with the name selected, so typing again starts a new search.
  const choose = (school: string) => {
    if (school === ASK) { onAsk?.(query.trim()); setEditing(false); setQuery(''); setActive(0); input.current?.blur(); return }
    onChange(school); setEditing(false); setQuery(''); setActive(0); reselect.current = true
  }
  const list = useRef<HTMLUListElement>(null)
  const reselect = useRef(false)
  useLayoutEffect(() => {
    if (reselect.current && document.activeElement === input.current) input.current?.select()
    reselect.current = false
  })
  // Keep the open list fully on screen: scroll just enough that it clears the fixed bottom navigation on phones.
  useLayoutEffect(() => {
    const el = list.current
    if (!el) return
    const nav = document.querySelector('.editorial-navigation')
    const navTop = nav && getComputedStyle(nav).position === 'fixed' ? nav.getBoundingClientRect().top : window.innerHeight
    const overlap = el.getBoundingClientRect().bottom + 8 - navTop
    const room = (input.current?.getBoundingClientRect().top ?? 0) - 8
    if (overlap > 0) window.scrollBy(0, Math.min(overlap, Math.max(room, 0)))
  }, [open, matches.length])
  const stop = () => { setEditing(false); setQuery(''); setActive(0) }
  return <div className={`school-search${className ? ' ' + className : ''}`}>
    <label htmlFor={`${id}-input`}>{titleCase(label)}</label>
    <div className="school-search-field">
      <input ref={input} id={`${id}-input`} type="text" role="combobox" autoComplete="off" spellCheck={false}
        aria-autocomplete="list" aria-expanded={open && options.length > 0} aria-controls={listId}
        aria-activedescendant={open && options.length ? `${id}-opt-${active}` : undefined}
        aria-describedby={`${id}-status`} placeholder={value && !editing ? undefined : placeholder}
        value={editing ? query : value}
        onFocus={() => { setEditing(true); setQuery('') }}
        onClick={() => { if (!editing) { setEditing(true); setQuery('') } }}
        onBlur={stop}
        onChange={e => {
          setEditing(true); setQuery(e.target.value); setActive(0)
          if (commitOnExactMatch) onChange(exactSchool(e.target.value, schools) ?? '')
        }}
        onKeyDown={e => {
          if (e.key === 'ArrowDown' && options.length) { e.preventDefault(); setActive(i => (i + 1) % options.length) }
          else if (e.key === 'ArrowUp' && options.length) { e.preventDefault(); setActive(i => (i - 1 + options.length) % options.length) }
          else if (e.key === 'Enter' && open && options.length) { e.preventDefault(); choose(options[Math.min(active, options.length - 1)]) }
          else if (e.key === 'Escape') { e.preventDefault(); stop(); input.current?.blur() }
        }} />
      {open && options.length > 0 && <ul ref={list} id={listId} role="listbox" aria-label="Suggested schools" className="school-search-list">
        {options.map((school, i) => <li key={school} id={`${id}-opt-${i}`} role="option" aria-selected={i === active}
          className={[i === active ? 'active' : '', school === ASK ? 'school-search-ask' : ''].join(' ').trim() || undefined} onMouseDown={e => e.preventDefault()} onClick={() => choose(school)}>{school === ASK ? <>Ask the Football Analyst: “{query.trim()}”</> : school}</li>)}
      </ul>}
    </div>
    {/* One line at a constant height: a status that grows or shrinks on blur would move the buttons below it mid-click. */}
    <p id={`${id}-status`} className="school-search-status" role="status">
      {exactHit ? <>Selected: <strong>{exactHit}</strong></> : editing ? ((value ? `Current: ${value} · ` : '') + (!query.trim() ? 'type a school name or abbreviation, like TTU' :
        matches.length ? `${matches.length} found` : askable ? 'no school match · press Enter to ask the Football Analyst' : `no match for “${query.trim()}”`)).replace(/^./, c => c.toUpperCase())
        : value ? <>Selected: <strong>{value}</strong></> : ''}
    </p>
  </div>
}
