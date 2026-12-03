# Projects and tasks — API contract

Every path below is relative to `BASE_URL`, with no `/studio` prefix. Authenticate with `X-API-Key: <STUDIO_KEY>`.

## Endpoint map

| Action | Method | Path |
|---|---|---|
| Workspace overview | GET | `/proyectos/all_components` |
| List projects | GET | `/proyectos` |
| Create project | POST | `/proyectos` |
| Update project | PUT | `/proyectos/{proyecto_id}` |
| Set one grouping field on many projects | POST | `/proyectos/campos_agrupacion/asignar` |
| List tasks | GET | `/proyectos/{proyecto_id}/tareas` |
| Create task | POST | `/proyectos/{proyecto_id}/tareas` |
| Update task | PUT | `/proyectos/{proyecto_id}/tareas/{tarea_id}` |
| Move task on the board | PUT | `/proyectos/{proyecto_id}/tareas/{tarea_id}/estado` |
| Assign components | POST | `/proyectos/{proyecto_id}/componentes` |
| Move or unassign a component | PUT | `/proyectos/componentes/mover` |
| Delete project / task / assignment | DELETE | **Rejected with 401. Web interface only.** |

---

## Component identifiers

The single most common mistake. Each type is identified differently. Always take the value from the `id` field that `GET /proyectos/all_components` returns for that component.

| `tipo` | Response group | What goes in `componente_id` | Shape | Example |
|---|---|---|---|---|
| `app` | `apps` | the artifact's **group** id, stable across versions | UUID string | `"3600f621-e90b-49d3-89dc-f5d1b79b9156"` |
| `workflow` | `workflows` | the workflow's **group** id (`scenario_group_id`), stable across versions | UUID string | `"f636b7f0-d6a2-46a0-8669-9f995a083002"` |
| `workflow` | `agents` | the agent's **group** id (`scenario_group_id`), stable across versions | UUID string | `"8b1c2e4a-5f3d-4c7b-9a10-2d6e8f0a1b3c"` |
| `tabla` | `tablas` | the table id | UUID string | `"dc32d317-a1c2-432e-9c95-0a53e24d2b9d"` |

For `app` the API also accepts the numeric version id and normalizes it to the group id. Do not rely on that: the numeric id changes with every push, the group id never does.

`tipo` accepts `app`, `workflow` and `tabla`.

**An agent is a workflow.** Every item under `agents` is a workflow whose `kind` is `"agent"`, and every item under `workflows` has `kind: "workflow"`. Both are assigned and moved with `tipo: "workflow"` and their `scenario_group_id`. The response key `agents` is a grouping, not a request type. The old `agente` type, with numeric ids from the legacy agents table, is deprecated: never send it, and never treat a numeric id as an agent identifier.

---

## Workspace overview

```http
GET /proyectos/all_components
GET /proyectos/all_components?proyecto_id=7
```

Omit `proyecto_id`, or pass `ALL`, for the entire workspace. Pass a project id to get only that project's components and tasks.

**The response is an array with one element.** Read `response[0]`, not `response`.

```jsonc
[
  {
    "id": "ALL",
    "titulo": "Todos",
    "descripcion": "Todos los componentes disponibles en el workspace",
    "fecha_creacion": "2026-08-29T00:14:48.127471+00:00",
    "tareas": [],
    "componentes": {
      "apps":      [ { "id": "3600f621-…", "titulo": "Mi App",     "descripcion": null, "fecha_creacion": "…", "kind": null } ],
      "workflows": [ { "id": "f636b7f0-…", "titulo": "Flujo",      "descripcion": null, "fecha_creacion": "…", "kind": "workflow" } ],
      "tablas":    [ { "id": "dc32d317-…", "titulo": "ventas",     "descripcion": null, "fecha_creacion": "…", "kind": null } ],
      "agents":    [ { "id": "8b1c2e4a-…", "titulo": "Atención",   "descripcion": null, "fecha_creacion": "…", "kind": "agent" } ]
    }
  }
]
```

This is the cheapest way to resolve every component identifier at once.

`kind` is `"workflow"` or `"agent"` on workflow items and `null` on apps and tables. An item under `agents` carries the agent's `scenario_group_id` as its `id`, exactly like a workflow.

---

## Projects

### List

```http
GET /proyectos
```

```jsonc
[
  {
    "id": "ALL",                    // virtual, always first
    "titulo": "Todos",
    "descripcion": "Todos los componentes disponibles en el workspace",
    "created_at": null,
    "updated_at": null,
    "owner_id": null,
    "tags": [],
    "campos_agrupacion": [],
    "componentes": { "apps": 111, "workflows": 87, "tablas": 42, "agents": 8 }
  },
  {
    "id": "12",                     // real project — numeric id, as a string
    "titulo": "Lanzamiento Q3",
    "descripcion": "Todo lo del release",
    "created_at": "2026-07-14T17:07:29.920104+00:00",
    "updated_at": "2026-07-14T17:07:29.920104+00:00",
    "owner_id": 41,                 // team member's usuario_id, or null
    "tags": ["ventas", "q1"],
    "campos_agrupacion": [ { "nombre": "Iniciativa", "valor": "Piloto" } ],
    "componentes": { "apps": 0, "workflows": 2, "tablas": 0, "agents": 0 }
  }
]
```

Every project carries `owner_id`, `tags` and `campos_agrupacion`. The virtual `ALL` project always reports `null`, `[]` and `[]`. The responses of `POST /proyectos` and `PUT /proyectos/{proyecto_id}` carry the same three fields. See **Owner, tags and grouping fields** below for their rules.

`componentes` here holds **counts**, not lists. `workflows` counts only workflows with `kind: "workflow"` and `agents` counts only workflows with `kind: "agent"`, so the two never overlap. The counts exclude orphans: a component deleted from its source table stops being counted even if the assignment row survives.

**The `ALL` project is virtual.** It does not exist in the database — it represents everything not assigned to a real project. Its `id` is the literal string `"ALL"`, and it cannot be renamed, deleted, or given tasks or components. `PUT /proyectos/ALL` fails validation because the path expects an integer.

Real project ids come back as **strings** here (`"12"`) but every path parameter takes the integer.

### Create

```http
POST /proyectos
Content-Type: application/json

{ "nombre": "Lanzamiento Q3", "descripcion": "Todo lo del release" }
```

`descripcion` is optional. Omit `equipo_id`: the Studio key supplies it, and any other value returns 403. Leading and trailing whitespace in `nombre` is trimmed.

`owner_id`, `tags` and `campos_agrupacion` are optional too:

```json
{
  "nombre": "Lanzamiento Q3",
  "owner_id": 41,
  "tags": ["ventas", "q1"],
  "campos_agrupacion": [ { "nombre": "Iniciativa", "valor": "Piloto" } ]
}
```

A project created without them starts with `owner_id: null`, `tags: []` and `campos_agrupacion: []`.

Returns 201 with the created project. Save the `id`.

### Update

```http
PUT /proyectos/{proyecto_id}
Content-Type: application/json

{ "nombre": "Nuevo nombre" }
```

Partial: send only the fields to change. A body with no field to change returns `400 Debes enviar al menos un campo para actualizar`. A field sent as `null` does not count, except `owner_id`, whose explicit `null` is a change: `{"tags": null}` alone returns 400, while `{"owner_id": null}` alone returns 200 and removes the owner.

The three newer fields do not follow the same rule:

| Field | Omitted | `null` | `[]` | A value |
|---|---|---|---|---|
| `owner_id` | kept | **owner removed** | — | owner set to that `usuario_id` |
| `tags` | kept | kept | all tags cleared | **replaces the whole list** |
| `campos_agrupacion` | kept | kept | all fields cleared | **replaces the whole list** |

**Never send back what you read unless you mean to change it.** `tags` and `campos_agrupacion` replace the full list, so a `PUT` that echoes a list read earlier silently undoes any change another person saved in between: the last write wins. To add one tag, read the project, append to its current list, and send the result right away. To change only the name or the description, leave the three fields out of the body.

### Owner, tags and grouping fields

**`owner_id`** is the `usuario_id` of a member of the project's team, or `null`. An id that is not a team member returns `422 El owner debe ser miembro del equipo.` The Studio credential cannot list team members: `GET /equipos/usuarios` accepts only a web session (JWT) and rejects the Studio key. Take the id from the user, or from the `owner_id` of another project in the same team; never guess one. If the owner later leaves the team, the project keeps the id; if the user account is deleted, `owner_id` becomes `null`.

**`tags`** is a list of strings, normalized before saving:

- each tag is trimmed, and empty tags are dropped;
- each tag must be 1–50 characters after trimming;
- a tag cannot contain a comma, or the request returns 422;
- at most 20 tags, or the request returns 422;
- repeats are removed ignoring case, keeping the first spelling;
- order is preserved.

`[" a ", "A", ""]` is saved as `["a"]`. Project tags are separate from task tags.

**`campos_agrupacion`** is a list of `{ "nombre", "valor" }` objects, the fields the web interface groups projects by:

- `nombre` is trimmed and must be 1–80 characters;
- `valor` is trimmed and must be 1–255 characters;
- at most 50 fields per project;
- two fields whose names match ignoring case and accents return 422. `"Área"` and `"area"`, or `"Año"` and `"ano"`, count as the same name.

The backend stores an internal `clave` with each field to compare names. **`clave` never appears in responses** and is never sent: send only `nombre` and `valor`.

### Set one grouping field on many projects

```http
POST /proyectos/campos_agrupacion/asignar
Content-Type: application/json

{
  "nombre": "Iniciativa",
  "valores": { "12": "Piloto", "15": "Piloto", "18": "Expansión" }
}
```

This is what "Crear agrupación" does in the web interface. For every project in `valores`, it sets the field `nombre` to that project's value and keeps the project's other fields. A field whose name already matches `nombre`, ignoring case and accents, is replaced. The field always moves to the end of each project's list and takes the spelling sent in this request: if a project had `"area"` and you assign `"Área"`, it ends up as `"Área"`. Projects not listed are not touched.

- `nombre` follows the same rules as in `campos_agrupacion`.
- `valores` maps a real project id, written as a JSON string key, to its value. It takes 1–500 entries. `"ALL"` or any non-numeric key returns 422.
- Every project must belong to the key's team. If one does not, the call returns `404 Proyectos no encontrados en el equipo: <ids>` and **writes nothing**.
- If any project would end up with more than 50 fields, the call returns `422 Proyectos con más de 50 campos: <ids>` and **writes nothing**.

Response 200, only with the projects it changed:

```json
{
  "12": [ { "nombre": "Iniciativa", "valor": "Piloto" } ],
  "15": [ { "nombre": "Área", "valor": "Ventas" }, { "nombre": "Iniciativa", "valor": "Piloto" } ],
  "18": [ { "nombre": "Iniciativa", "valor": "Expansión" } ]
}
```

Prefer this endpoint over one `PUT` per project when the goal is one field across several projects: it touches only that field, so it cannot overwrite other fields or tags.

---

## Tasks

The board has four states, in flow order:

```
backlog → pending → on_going → done
```

Any other value returns 400 with the valid list. Task listings come back ordered by that flow and then by creation date.

### List

```http
GET /proyectos/{proyecto_id}/tareas
GET /proyectos/{proyecto_id}/tareas?estado=on_going
```

```jsonc
[
  {
    "id": 2,                        // numeric, unlike the project id
    "proyecto_id": 3,
    "nombre": "Revisar el copy del landing",
    "descripcion": "Pasada final antes del release",
    "estado": "on_going",
    "fecha_entrega": null,          // "YYYY-MM-DD" when set
    "tags": [],
    "created_at": "2026-05-27T17:05:59.891228+00:00",
    "updated_at": "2026-05-27T17:13:18.504403+00:00"
  }
]
```

### Create

```http
POST /proyectos/{proyecto_id}/tareas
Content-Type: application/json

{
  "nombre": "Revisar el copy del landing",
  "descripcion": "Pasada final antes del release",
  "estado": "backlog",
  "fecha_entrega": "2026-09-15",
  "tags": ["urgente", "marketing"]
}
```

Only `nombre` is required. `estado` defaults to `backlog`, `fecha_entrega` to null, `tags` to `[]`. Dates are `YYYY-MM-DD`. Returns 201.

### Update

```http
PUT /proyectos/{proyecto_id}/tareas/{tarea_id}
Content-Type: application/json

{ "estado": "on_going", "fecha_entrega": "2026-09-20" }
```

Partial: an omitted field keeps its value. **`tags` behaves differently from the rest** — omitting it or sending `null` keeps the current tags, and sending `[]` clears them all. There is no way to clear `descripcion` or `fecha_entrega` back to null through this endpoint.

Sending none of `nombre`, `descripcion`, `estado` or `fecha_entrega` returns 400.

### Move on the board

```http
PUT /proyectos/{proyecto_id}/tareas/{tarea_id}/estado
Content-Type: application/json

{ "estado": "done" }
```

The drag-and-drop shortcut. Same effect as the update above with only `estado`, but it is the endpoint the board uses. Prefer it when the state is the only thing changing.

**Its response always reports `tags: []`, even when the task has tags.** The stored tags are not touched — only this endpoint's response omits them. Do not feed that response back into an update, and do not tell the user their tags were cleared. Re-read with `GET /proyectos/{proyecto_id}/tareas` if you need the real tags.

---

## Components in a project

### Assign

```http
POST /proyectos/{proyecto_id}/componentes
Content-Type: application/json

[
  { "tipo": "app",      "componente_id": "3600f621-e90b-49d3-89dc-f5d1b79b9156" },
  { "tipo": "tabla",    "componente_id": "dc32d317-a1c2-432e-9c95-0a53e24d2b9d" },
  { "tipo": "workflow", "componente_id": "f636b7f0-d6a2-46a0-8669-9f995a083002" },
  { "tipo": "workflow", "componente_id": "8b1c2e4a-5f3d-4c7b-9a10-2d6e8f0a1b3c" }
]
```

The last item assigns an agent: it uses `tipo: "workflow"` with the agent's `scenario_group_id`, taken from the `agents` group. The agent keeps its `kind` and still appears under `agents`.

The body is an array; an empty one returns 400. Response: `{"asignados": 4, "proyecto_id": 7}`.

**A component belongs to at most one project.** Assigning one that already sits elsewhere **moves** it, silently and with no warning in the response. Check `GET /proyectos/all_components?proyecto_id=…` first when it matters, and tell the user before doing it in bulk.

Every component must belong to the key's team. One that does not returns `404 El componente {tipo}/{id} no existe en tu equipo`, and the whole call stops there — components earlier in the array have already been assigned. Validate the list before sending.

### Move or unassign

```http
PUT /proyectos/componentes/mover
Content-Type: application/json

{ "tipo": "app", "componente_id": "3600f621-…", "proyecto_id_destino": 7 }
```

Note the path: `/proyectos/componentes/mover`, with no project id in it.

Set `proyecto_id_destino` to `null` to take the component out of every project. It returns to the virtual `ALL` project; nothing is destroyed. This is how Studio unassigns, since `DELETE /proyectos/{id}/componentes` rejects the Studio credential.

Response: `{"movido": true, "tipo": "app", "componente_id": "3600f621-…", "proyecto_id_destino": 7}`.

To move an agent, send `tipo: "workflow"` and the agent's `scenario_group_id`:

```json
{ "tipo": "workflow", "componente_id": "8b1c2e4a-5f3d-4c7b-9a10-2d6e8f0a1b3c", "proyecto_id_destino": 7 }
```

Moving a component between projects never changes whether it is an agent or a workflow. That is a separate workflow operation documented in `manage-puente-workflows`.

---

## Errors

| Status | Message | What it means | What to do |
|---|---|---|---|
| `401` | on any DELETE | Studio never deletes, by design | Tell the user to use the web interface |
| `401` | `Invalid or revoked Studio API key` | Key wrong, revoked, or not `tipo='studio'` | Regenerate it at app.puente.xyz → Configuración |
| `401` | `Not authenticated` | No `X-API-Key` header at all | Add the header |
| `403` | `Studio API key cannot access the requested team` | An `equipo_id` other than the key's was sent | Omit the field entirely |
| `404` | `El componente {tipo}/{id} no existe en tu equipo` | Wrong identifier, the component is another team's, or an agent was sent with a numeric id | Re-resolve it with `GET /proyectos/all_components`; send agents as `tipo: "workflow"` with their UUID |
| `403` | permission error on `POST /proyectos/campos_agrupacion/asignar` | The credential cannot update projects in its team | Ask the user to run it from an account that can edit projects |
| `404` | `Proyecto no encontrado.` | The project does not exist or belongs to another team | Verify with `GET /proyectos` |
| `404` | `Proyectos no encontrados en el equipo: <ids>` | An id in `valores` is not a project of the key's team; nothing was written | Drop or fix those ids after checking `GET /proyectos` |
| `404` | `Tarea no encontrada.` | The task does not exist in that project | Verify with `GET /proyectos/{id}/tareas` |
| `400` | `Debes enviar al menos un campo para actualizar` | Empty PUT body | Include at least one field |
| `400` | `Estado inválido` | State outside the enum | Use `backlog`, `pending`, `on_going` or `done` |
| `400` | `Tipo de componente inválido` | `tipo` outside the enum | Use `app`, `workflow` or `tabla`; agents use `workflow` |
| `422` | `El owner debe ser miembro del equipo.` | `owner_id` is not a member of the project's team | Ask the user for a member's `usuario_id` |
| `422` | `Proyectos con más de 50 campos: <ids>` | The assignment would leave those projects with more than 50 grouping fields; nothing was written | Clear unused fields with `PUT` first, or leave those projects out |
| `422` | validation error | Wrong field type or shape, more than 20 tags, a tag with a comma, a tag or grouping field outside its length limit, two grouping fields with the same name, or a non-numeric key in `valores` | Read the message: it names the field |

A 401 on a DELETE and a 401 from a bad key look alike at the status level. Tell them apart by the method: if you sent a DELETE, the credential is working fine and the operation is simply not available to it.
