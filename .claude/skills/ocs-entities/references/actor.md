# Entidad: Actor / Participante

Persona, comunidad u organización con relación directa y explícita con un proyecto. Su **postura** respecto al proyecto (en contra, neutral, a favor), medida desde la población afectada, se lee hoy del grupo de su tipo de participación.

## Modelos principales

- **`actor.Actor`** — registro permanente y reutilizable. Campos clave: `name`, `sector` (FK), `belongs` (M2M → Belong), `indigenous_groups` (M2M → IndigenousGroup), `parent_actor` (FK a sí mismo), `geo_reach`.
- **`actor.Participant`** — vínculo entre un `Actor` y una `Mention`. Un mismo actor puede participar en múltiples menciones con distintas posiciones. Tiene `participant_types` (M2M → ParticipantType).
- El interés del participante en el proyecto no es un dato capturado: solo existe el texto libre `interest_text` que propone la IA en la precaptura (crudo en `Article.pre_capture`, hidratado por participante en `Note.pre_mentions`), que el dashboard muestra de solo lectura a quien valida mientras el status de la nota tenga `open_editor`, es decir, mientras no esté aprobada (`ParticipantsToolbar.vue::aiText`). Nunca se guarda en `Participant`.
- **`actor.Member`** — relación entre un actor individual y uno colectivo(`actor_individual`, `actor_collective`, `membership_type`).

## Catálogos vinculados a Participant:

**`ParticipantGroup`** / **`ParticipantType`** (modelos propios en `classify/models.py`, dos niveles) — clasifican el tipo de participación en el proyecto. La fuente canónica de la postura es el grupo: el índice de actores del mapa público (`api/api/views/map/index_builder.py`) la lee de `participant_group_id` (`oppose → 1`, `neutral → 2`, `support → 3`). `ParticipantType.position` (choices `POSITION_CHOICES`) existe pero no es canónico. Está decidido sacar la postura de los grupos; si va en la participación o en cada par participación-tipo sigue abierto. Mientras no se implemente, vale el grupo.

## Catálogos vinculados al Actor:

**`SectorGroup`** / **`Sector`** (modelos propios en `classify/models.py`, dos niveles: `Sector.sector_group`) — sector o ámbito al que pertenece el actor (ej. "Institución federal", "Empresa privada", "Ciudadanía Organizada").

**`Belong`** (modelo plano en `classify/models.py`) — grupos de vulnerabilidad o identidad a los que pertenece el actor. Valores fijos: `Afectado` · `Habitante` · `Indígena` · `Campesino` · `Líder` · `Trabajador` · `Urbano` · `Organización de mujeres` · `Participación sobresaliente de mujeres` · `Tiene Protección`.

**`IndigenousGroup`** — pueblo o nación indígena específica. Las entradas con `is_official` son los 71 pueblos del Catálogo Nacional del INPI, con nombre «Autodenominación (Denominación DOF)» —o la denominación sola cuando coinciden—, sus demás formas en `alternative_names` (texto separado por comas, entra en la búsqueda; nunca repite el nombre ni ninguna de sus dos partes, regla de `utils/alternative_names.py::join_names`) y los estados donde el INPI les registra comunidades en `states` (M2M → `space_time.State`). Las cargan `load_inpi_catalog`, `tidy_indigenous_groups` y `merge_indigenous_groups` (en ese orden); una absorbida que queda sin actores se borra (su nombre pasa a los alternativos del destino; los ids para deshacer quedan solo en la salida del comando), y la que retiene actores queda `could_reclassify`.
