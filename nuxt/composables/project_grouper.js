// A project may hang from another (`parent_project`) and has its own
// `is_grouper` flag; nothing ties the two, and both mismatches are allowed
// on purpose. These texts only tell the editor.

function projectsCount(count) {
  return count === 1 ? 'un proyecto' : `${count} proyectos`
}

export function groupsUnmarkedText(count) {
  return `Agrupa ${projectsCount(count)}, pero no está marcado como agrupador.`
}

export function groupsShortText(count) {
  return `Agrupa ${projectsCount(count)}`
}

export const GROUPER_EMPTY_TEXT =
  'Está marcado como agrupador, pero no agrupa ningún proyecto.'

export const GROUPER_EMPTY_SHORT_TEXT = 'No agrupa proyectos'

export const PARENT_UNMARKED_TEXT =
  'Su proyecto agrupador no está marcado como agrupador.'

// Only payloads that carry the parent's flag can tell; a missing flag is
// not a mismatch.
export function hasUnmarkedParent(project) {
  return project?.parent_project_full?.is_grouper === false
}
