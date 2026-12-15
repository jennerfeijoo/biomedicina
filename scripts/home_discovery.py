"""Render home navigation from the same pathways used by the catalog."""
from html import escape
import re


SYMBOLS = (
    '<ellipse cx="20" cy="20" rx="18" ry="7" transform="rotate(40 20 20)"/><ellipse cx="20" cy="20" rx="18" ry="7" transform="rotate(-40 20 20)"/><circle cx="20" cy="20" r="2"/>',
    '<path d="M7 3c0 20 26 14 26 34M32 3C32 23 7 17 7 37M9 10h21M14 15h12M14 25h12M10 30h20"/>',
    '<path d="M8 32a9 9 0 0 1 0-13L19 8a9 9 0 0 1 13 13L21 32a9 9 0 0 1-13 0ZM13 14l13 13M21 12l3-3"/>',
    '<rect x="9" y="9" width="22" height="22" rx="4"/><path d="M14 3v6m6-6v6m6-6v6M14 31v6m6-6v6m6-6v6M3 14h6m-6 6h6m-6 6h6m22-12h6m-6 6h6m-6 6h6"/><rect x="15" y="15" width="10" height="10" rx="2"/>',
    '<path d="M2 21h7l4-9 5 20 5-26 4 15h11"/>',
    '<circle cx="24" cy="7" r="4"/><path d="m6 19 8-7 8 4 5 6 9-3M22 16l-6 10-10 9m10-9 10 1 6 9"/>',
    '<ellipse cx="20" cy="9" rx="14" ry="5"/><path d="M6 9v22c0 7 28 7 28 0V9M6 20c0 7 28 7 28 0"/>',
    '<circle cx="20" cy="20" r="16"/><ellipse cx="20" cy="20" rx="7" ry="16"/><path d="M4 20h32M8 10q12 6 24 0M8 30q12-6 24 0"/>',
)


def render_discovery(payload):
    tracks = {track['id']: track for track in payload['tracks']}
    families, sections = [], []
    for number, group in enumerate(payload['groups'], 1):
        group_id = escape(group['id'], quote=True)
        title = escape(group['title'])
        description = escape(group['description'])
        families.append(
            f'<a class="entry-card" href="#rutas-{group_id}">'
            f'<svg class="entry-icon" viewBox="0 0 40 40" aria-hidden="true">{SYMBOLS[(number - 1) % len(SYMBOLS)]}</svg>'
            f'<span class="entry-number">{number:02d}</span>'
            f'<div><h3>{title}</h3><p>{description}</p></div>'
            f'<span class="entry-action">Explorar {len(group["tracks"])} rutas →</span></a>'
        )
        links = []
        for track_id in group['tracks']:
            track = tracks[track_id]
            safe_id = escape(track_id, quote=True)
            scope = track.get('scope_note', '')
            scope_html = f'<small class="route-scope">{escape(scope)}</small>' if scope else ''
            links.append(
                f'<a class="route-link" href="catalogo/index.html?track={safe_id}#asignaturas">'
                f'<strong>{escape(track["title"])}</strong>'
                f'<p>{escape(track["question"])}</p>{scope_html}'
                f'<small data-track-count="{safe_id}">{len(track["subjects"])} asignaturas →</small></a>'
            )
        sections.append(
            f'<section class="route-group" id="rutas-{group_id}" aria-labelledby="group-{group_id}">'
            f'<h3 id="group-{group_id}">{title}</h3>'
            f'<div class="route-list">{"".join(links)}</div></section>'
        )
    references = ''.join(
        f'<li><a href="{escape(source["url"], quote=True)}">{escape(source["institution"])}</a>'
        f' — {escape(source["contribution"])}</li>'
        for source in payload['curricular_references']
    )
    sections.append(
        '<details class="curriculum-references"><summary>Cómo se organizan estas rutas</summary>'
        '<p>La organización conecta las asignaturas de CitoNauta y se contrastó con programas universitarios '
        'de distintas regiones. Las familias se solapan y no agotan todos los campos de la biomedicina.</p>'
        f'<ul>{references}</ul><p>{escape(payload["editorial_basis"])}</p></details>'
    )
    return {'families': '<div class="entry-grid">' + '\n'.join(families) + '</div>',
            'routes': '\n'.join(sections)}


def update_home(source, payload):
    for name, rendered in render_discovery(payload).items():
        pattern = rf'<!-- home-{name}:start -->.*?<!-- home-{name}:end -->'
        replacement = f'<!-- home-{name}:start -->\n{rendered}\n<!-- home-{name}:end -->'
        source, count = re.subn(pattern, lambda _: replacement, source, flags=re.S)
        if count != 1:
            raise ValueError(f'Expected one home-{name} block, found {count}')
    return source
