from dash import Dash, html, dcc, callback, Output, Input, State, ALL, ctx
from dash.exceptions import PreventUpdate
import dash_cytoscape as cyto
import urllib.parse
from mock import mock_search

app = Dash()

# --- SVG icons (Lucide) ---

def _icon(svg, btn_id, title=''):
    src = 'data:image/svg+xml;utf8,' + urllib.parse.quote(svg)
    return html.Button(
        html.Img(src=src, style={'display': 'block'}),
        id=btn_id, n_clicks=0, title=title,
        style={'background': 'none', 'border': 'none', 'cursor': 'pointer',
               'padding': '6px', 'borderRadius': '4px', 'lineHeight': 0},
    )

_SVG_PANEL  = '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#555" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M15 3v18"/></svg>'
_SVG_TRASH  = '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#555" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/><line x1="10" x2="10" y1="11" y2="17"/><line x1="14" x2="14" y1="11" y2="17"/></svg>'
_SVG_BRANCH = '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#888" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="6" y1="3" x2="6" y2="15"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9"/></svg>'
_BRANCH_SRC = 'data:image/svg+xml;utf8,' + urllib.parse.quote(_SVG_BRANCH)

_STYLESHEET = [
    {'selector': 'node', 'style': {'label': 'data(label)'}},
    {'selector': '.query',    'style': {'background-color': '#4361ee'}},
    {'selector': '.document', 'style': {'background-color': '#e76f51'}},
    {'selector': '.results',  'style': {'background-color': '#2a9d8f'}},
]

_PANE_STYLE = {
    'width': '75%', 'height': '100%', 'overflowY': 'auto',
    'borderLeft': '1px solid #ccc', 'padding': '16px',
    'boxSizing': 'border-box', 'background': 'white',
}

# --- Helpers ---

def get_pane_key(node_id):
    if not node_id:
        return None
    if node_id in ('__query__', '__count__'):
        return '__main__'
    if node_id.startswith('subcount_'):
        return 'branch_' + node_id[len('subcount_'):]
    if node_id.startswith('branch_'):
        return node_id
    return None


def get_pane_group(node_id, all_results):
    key = get_pane_key(node_id)
    if not key:
        return None, None
    group = all_results.get(key)
    if not group:
        return None, None
    # Clicking a branch node itself → show only that single doc
    if node_id.startswith('branch_') and 'doc' in group:
        return key, {'label': group['label'], 'results': [group['doc']]}
    return key, group


def make_result_item(doc, group_key):
    return html.Div([
        html.Button(
            html.Img(src=_BRANCH_SRC),
            id={'type': 'branch-btn', 'index': doc['id'], 'group': group_key},
            n_clicks=0, title='Brancher',
            style={'position': 'absolute', 'top': '8px', 'right': '0',
                   'background': 'none', 'border': 'none', 'cursor': 'pointer', 'lineHeight': 0},
        ),
        html.Strong(doc['author'] or '—'),
        html.P(doc['text'], style={'margin': '4px 0 0', 'fontSize': '13px', 'color': '#555', 'paddingRight': '24px'}),
    ], style={'position': 'relative', 'padding': '10px 0', 'borderBottom': '1px solid #eee'})


def make_pane_content(group, group_key):
    header = html.Div(
        f"Résultats pour : {group['label']}",
        style={'fontWeight': 'bold', 'fontSize': '13px', 'color': '#888',
               'marginBottom': '12px', 'paddingBottom': '8px', 'borderBottom': '2px solid #eee'},
    )
    return [header] + [make_result_item(doc, group_key) for doc in group['results']]


# --- Layout ---

app.layout = html.Div([
    html.Div([
        dcc.Input(
            id='search-input', type='text', placeholder='Rechercher...', debounce=True,
            style={'flex': 1, 'padding': '8px 12px', 'fontSize': '16px', 'border': '1px solid #ccc', 'borderRadius': '4px 0 0 4px', 'outline': 'none'},
        ),
        html.Button(
            'Rechercher', id='search-button',
            style={'padding': '8px 16px', 'fontSize': '16px', 'background': '#4361ee', 'color': 'white', 'border': 'none', 'borderRadius': '0 4px 4px 0', 'cursor': 'pointer'},
        ),
    ], style={'width': '100%', 'height': '200px', 'borderBottom': '1px solid #ccc', 'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center', 'padding': '0 24px', 'boxSizing': 'border-box'}),

    html.Div([
        _icon(_SVG_PANEL, 'toggle-pane-btn', 'Afficher / masquer les résultats'),
        _icon(_SVG_TRASH, 'delete-node-btn', 'Supprimer la node sélectionnée'),
    ], style={'height': '40px', 'borderBottom': '1px solid #eee', 'background': '#fafafa',
              'display': 'flex', 'alignItems': 'center', 'padding': '0 8px', 'gap': '4px'}),

    html.Div([
        cyto.Cytoscape(
            id='cytoscape-two-nodes',
            layout={'name': 'breadthfirst', 'roots': '[id = "__query__"]', 'directed': True},
            style={'width': '100%', 'height': '100%'},
            elements=[],
            stylesheet=_STYLESHEET,
            autoRefreshLayout=True,
        ),
        html.Div(id='results-pane', style={**_PANE_STYLE, 'display': 'none'}),
    ], style={'display': 'flex', 'height': 'calc(100vh - 240px)'}),

    dcc.Store(id='all-results-store', data={}),
    dcc.Store(id='graph-store', data=[]),
    dcc.Store(id='pane-open', data=False),
    dcc.Store(id='selected-node', data=None),
])

# --- Callbacks ---

@callback(
    Output('all-results-store', 'data'),
    Output('graph-store', 'data'),
    Input('search-button', 'n_clicks'),
    State('search-input', 'value'),
    prevent_initial_call=True,
)
def run_search(_n, query):
    results = mock_search(query or '', {})
    result_dicts = [{'id': str(doc.id), 'author': doc.author, 'text': doc.text, 'chunk': doc.chunk} for doc in results]
    all_results = {
        '__main__': {
            'label': query or '(vide)',
            'results': result_dicts,
            'parent_node': '__query__',
            'count_node': '__count__',
        }
    }
    elements = [
        {'data': {'id': '__query__', 'label': query or '(vide)'}, 'classes': 'query'},
        {'data': {'id': '__count__', 'label': f'{len(results)} résultats'}, 'classes': 'results'},
        {'data': {'source': '__query__', 'target': '__count__'}},
    ]
    return all_results, elements


@callback(
    Output('pane-open', 'data'),
    Input('toggle-pane-btn', 'n_clicks'),
    State('pane-open', 'data'),
    prevent_initial_call=True,
)
def toggle_pane(_n, is_open):
    return not is_open



# Quand on clique une node ça mets à jour 2 stores 
@callback(
    Output('selected-node', 'data'),
    Output('pane-open', 'data', allow_duplicate=True),
    Input('cytoscape-two-nodes', 'tapNode'),
    State('pane-open', 'data'),
    prevent_initial_call=True,
)
def on_node_click(tap_node, pane_open):
    if not tap_node:
        return None, pane_open
    node_id = tap_node['data']['id']
    has_results = node_id.startswith(('branch_', 'subcount_', '__'))
    return node_id, True if has_results else pane_open


@callback(
    Output('graph-store', 'data', allow_duplicate=True),
    Input('delete-node-btn', 'n_clicks'),
    State('selected-node', 'data'),
    State('graph-store', 'data'),
    prevent_initial_call=True,
)
def delete_node(_n, node_id, elements):
    if not node_id or not elements:
        raise PreventUpdate
    return [
        e for e in elements
        if e['data'].get('id') != node_id
        and e['data'].get('source') != node_id
        and e['data'].get('target') != node_id
    ]


@callback(
    Output('all-results-store', 'data', allow_duplicate=True),
    Output('graph-store', 'data', allow_duplicate=True),
    Input({'type': 'branch-btn', 'index': ALL, 'group': ALL}, 'n_clicks'),
    State('all-results-store', 'data'),
    State('graph-store', 'data'),
    prevent_initial_call=True,
)
def branch_result(n_clicks_list, all_results, elements):
    if not any(n_clicks_list) or not isinstance(ctx.triggered_id, dict):
        raise PreventUpdate

    doc_id = ctx.triggered_id['index']
    group_key = ctx.triggered_id['group']
    group = all_results.get(group_key, {})
    branched = next((r for r in group.get('results', []) if r['id'] == doc_id), None)
    if not branched:
        raise PreventUpdate

    remaining = [r for r in group['results'] if r['id'] != doc_id]
    sub_results_raw = mock_search(branched['chunk'] or '', {})
    sub_result_dicts = [{'id': str(d.id), 'author': d.author, 'text': d.text, 'chunk': d.chunk} for d in sub_results_raw]

    branch_key = f'branch_{doc_id}'
    parent_node = group['parent_node']
    count_node = group['count_node']

    new_all_results = {
        **all_results,
        group_key: {**group, 'results': remaining},
        branch_key: {
            'label': f"{branched['chunk']} ({branched['author'] or doc_id})",
            'results': sub_result_dicts,
            'doc': branched,
            'parent_node': branch_key,
            'count_node': f'subcount_{doc_id}',
        },
    }

    new_elements = [
        e for e in elements
        if e['data'].get('id') != count_node
        and not (e['data'].get('source') == parent_node and e['data'].get('target') == count_node)
    ]
    new_elements += [
        {'data': {'id': count_node, 'label': f'{len(remaining)} résultats'}, 'classes': 'results'},
        {'data': {'source': parent_node, 'target': count_node}},
        {'data': {'id': branch_key, 'label': branched['author'] or doc_id}, 'classes': 'document'},
        {'data': {'source': parent_node, 'target': branch_key}},
        {'data': {'id': f'subcount_{doc_id}', 'label': f'{len(sub_result_dicts)} résultats'}, 'classes': 'results'},
        {'data': {'source': branch_key, 'target': f'subcount_{doc_id}'}},
    ]
    return new_all_results, new_elements


@callback(
    Output('results-pane', 'children'),
    Output('results-pane', 'style'),
    Output('cytoscape-two-nodes', 'elements'),
    Output('cytoscape-two-nodes', 'style'),
    Input('selected-node', 'data'),
    Input('all-results-store', 'data'),
    Input('pane-open', 'data'),
    Input('graph-store', 'data'),
)
def render_ui(selected_node, all_results, pane_open, elements):
    group_key, group = get_pane_group(selected_node, all_results)

    show_pane = pane_open and bool(group)
    pane_style = {**_PANE_STYLE, 'display': 'block' if show_pane else 'none'}
    cyto_style = {'width': '25%' if show_pane else '100%', 'height': '100%'}
    pane_content = make_pane_content(group, group_key) if group else []

    return pane_content, pane_style, elements or [], cyto_style


if __name__ == "__main__":
    app.run(debug=True)