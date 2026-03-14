from dash import Dash, html, dcc, callback, Output, Input, State, ALL, ctx
from dash.exceptions import PreventUpdate
import dash_cytoscape as cyto
import urllib.parse

import db
from mock import mock_search

app = Dash()

# ===================================================================================
# Tout ça se sont les styles du projet 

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
    {'selector': 'node',      'style': {'label': 'data(label)'}},
    {'selector': '.query',    'style': {'background-color': '#4361ee'}},
    {'selector': '.document', 'style': {'background-color': '#e76f51'}},
    {'selector': '.results',  'style': {'background-color': '#2a9d8f'}},
]

_PANE_STYLE = {
    'width': '75%', 'height': '100%', 'overflowY': 'auto',
    'borderLeft': '1px solid #ccc', 'padding': '16px',
    'boxSizing': 'border-box', 'background': 'white',
}
# =================================================================================


# =======================================================================================================================
# ici on a les components -> le résultat individuel puis l'ensemble des résultats avec le header

def make_result_item(doc: dict, group_key: str):
    return html.Div([
        html.Button(
            html.Img(src=_BRANCH_SRC),
            id={'type': 'branch-btn', 'index': str(doc['result_id']), 'group': group_key},
            n_clicks=0, title='Brancher',
            style={'position': 'absolute', 'top': '8px', 'right': '0',
                   'background': 'none', 'border': 'none', 'cursor': 'pointer', 'lineHeight': 0},
        ),
        html.Strong(doc.get('author') or '—'),
        html.P(doc.get('text'), style={'margin': '4px 0 0', 'fontSize': '13px', 'color': '#555', 'paddingRight': '24px'}),
    ], style={'position': 'relative', 'padding': '10px 0', 'borderBottom': '1px solid #eee'})


def make_pane_content(group_key: str, label: str, results: list):
    header = html.Div(
        f"Résultats pour : {label}",
        style={'fontWeight': 'bold', 'fontSize': '13px', 'color': '#888',
               'marginBottom': '12px', 'paddingBottom': '8px', 'borderBottom': '2px solid #eee'},
    )
    return [header] + [make_result_item(doc, group_key) for doc in results]

# ========================================================================================================================

# --- Helpers ---

def get_pane_data(node_id: str | None, query_id_map: dict) -> tuple:
    """Returns (group_key, label, results) from DB, or (None, None, None)."""
    if not node_id:
        return None, None, None

    # Branch node → show the single branched document
    if node_id.startswith('branch_'):
        result_id = int(node_id[len('branch_'):])
        doc = db.get_result(result_id)
        if not doc:
            return None, None, None
        q_id = query_id_map.get(node_id)
        label = db.get_query(q_id).get('query', doc.get('chunk', '')) if q_id else doc.get('chunk', '')
        return node_id, label, [doc]

    # Count / subcount node → show the group's results
    if node_id in ('__query__', '__count__'):
        key = '__main__'
    elif node_id.startswith('subcount_'):
        key = 'branch_' + node_id[len('subcount_'):]
    else:
        return None, None, None

    q_id = query_id_map.get(key)
    if not q_id:
        return None, None, None

    label = db.get_query(q_id).get('query', '')
    results = db.get_results(q_id)
    return key, label, results



# --- Layout ---

app.layout = html.Div([
    
    # Barre de Recherche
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


    # Main content en dessous
    html.Div([

        # Le graph
        cyto.Cytoscape(
            id='cytoscape-two-nodes',
            layout={'name': 'breadthfirst', 'roots': '[id = "__query__"]', 'directed': True},
            style={'width': '100%', 'height': '100%'},
            elements=[],
            stylesheet=_STYLESHEET,
            autoRefreshLayout=True,
        ),

        # Le sidepane
        html.Div(id='results-pane', style={**_PANE_STYLE, 'display': 'none'}),

    ], style={'display': 'flex', 'height': 'calc(100vh - 240px)'}),

    # On a tous les stores qui calquent le fonctionnement des states en React
    dcc.Store(id='query-id-map', data={}),
    dcc.Store(id='graph-store', data=[]),
    dcc.Store(id='pane-open', data=False),
    dcc.Store(id='selected-node', data=None),
])

# --- Callbacks ---


# Ici c'est la recherche initiale
# __query__ est l'id de la recherche initiale 
# __count__ est l'id du nombre de résultats de la recherche initiale ce sont 2 nodes particulières

@callback(
    Output('query-id-map', 'data'),
    Output('graph-store', 'data'),
    Input('search-button', 'n_clicks'),
    State('search-input', 'value'),
    prevent_initial_call=True,
)
def run_search(_n, query):
    query_id, docs = mock_search(query or '', {})
    elements = [
        {'data': {'id': '__query__', 'label': query or '(vide)'}, 'classes': 'query'},
        {'data': {'id': '__count__', 'label': f'{len(docs)} résultats'}, 'classes': 'results'},
        {'data': {'source': '__query__', 'target': '__count__'}},
    ]
    return {'__main__': query_id}, elements



# Permet d'ouvrir le bon sidepane quand une note est cliquée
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

"""
# En réalité ce callback pourrait être utile pour dépoluer le graph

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
"""

@callback(
    Output('query-id-map', 'data', allow_duplicate=True),
    Output('graph-store', 'data', allow_duplicate=True),
    Input({'type': 'branch-btn', 'index': ALL, 'group': ALL}, 'n_clicks'),
    State('query-id-map', 'data'),
    State('graph-store', 'data'),
    prevent_initial_call=True,
)
def branch_result(n_clicks_list, query_id_map, elements):
    if not any(n_clicks_list) or not isinstance(ctx.triggered_id, dict):
        raise PreventUpdate

    result_id = int(ctx.triggered_id['index'])
    group_key = ctx.triggered_id['group']

    parent_query_id = query_id_map.get(group_key)
    if not parent_query_id:
        raise PreventUpdate

    branched = db.get_result(result_id)
    if not branched:
        raise PreventUpdate

    db.remove_result_from_query(parent_query_id, result_id)

    branch_key = f'branch_{result_id}'
    sub_query_id, sub_docs = mock_search(
        branched['chunk'] or '', {},
        parent_id=parent_query_id,
        root_id=result_id,
    )

    # Derive graph parent/count nodes from group_key (no store metadata needed)
    if group_key == '__main__':
        parent_node, count_node = '__query__', '__count__'
    else:
        parent_node = group_key
        count_node = f'subcount_{group_key[len("branch_"):]}'

    remaining_count = len(db.get_results(parent_query_id))

    new_elements = [
        e for e in elements
        if e['data'].get('id') != count_node
        and not (e['data'].get('source') == parent_node and e['data'].get('target') == count_node)
    ]
    new_elements += [
        {'data': {'id': count_node, 'label': f'{remaining_count} résultats'}, 'classes': 'results'},
        {'data': {'source': parent_node, 'target': count_node}},
        {'data': {'id': branch_key, 'label': branched.get('author') or str(result_id)}, 'classes': 'document'},
        {'data': {'source': parent_node, 'target': branch_key}},
        {'data': {'id': f'subcount_{result_id}', 'label': f'{len(sub_docs)} résultats'}, 'classes': 'results'},
        {'data': {'source': branch_key, 'target': f'subcount_{result_id}'}},
    ]
    return {**query_id_map, branch_key: sub_query_id}, new_elements


@callback(
    Output('results-pane', 'children'),
    Output('results-pane', 'style'),
    Output('cytoscape-two-nodes', 'elements'),
    Output('cytoscape-two-nodes', 'style'),
    Input('selected-node', 'data'),
    Input('query-id-map', 'data'),
    Input('pane-open', 'data'),
    Input('graph-store', 'data'),
)
def render_ui(selected_node, query_id_map, pane_open, elements):
    group_key, label, results = get_pane_data(selected_node, query_id_map)

    show_pane = pane_open and bool(results)
    pane_style = {**_PANE_STYLE, 'display': 'block' if show_pane else 'none'}
    cyto_style = {'width': '25%' if show_pane else '100%', 'height': '100%'}
    pane_content = make_pane_content(group_key, label, results) if results else []

    return pane_content, pane_style, elements or [], cyto_style


if __name__ == "__main__":
    app.run(debug=True)