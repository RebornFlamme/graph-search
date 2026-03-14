from dash import Dash, html, dcc, callback, Output, Input, State
import dash_cytoscape as cyto
from mock import mock_search

app = Dash()

app.layout = html.Div([
    html.Div(children=[
        dcc.Input(
            id='search-input',
            type='text',
            placeholder='Rechercher...',
            debounce=True,
            style={'flex': 1, 'padding': '8px 12px', 'fontSize': '16px', 'border': '1px solid #ccc', 'borderRadius': '4px 0 0 4px', 'outline': 'none'},
        ),
        html.Button(
            'Rechercher',
            id='search-button',
            style={'padding': '8px 16px', 'fontSize': '16px', 'background': '#4361ee', 'color': 'white', 'border': 'none', 'borderRadius': '0 4px 4px 0', 'cursor': 'pointer'},
        ),
    ], style={'width': '100%', 'height': '200px', 'border-bottom': 'solid', 'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center', 'padding': '0 24px', 'boxSizing': 'border-box'}),

    html.Div([
        cyto.Cytoscape(
            id='cytoscape-two-nodes',
            layout={'name': 'preset'},
            style={'width': '100%', 'height': '100%'},
            elements=[]
        ),
        html.Div(
            id='results-pane',
            style={
                'display': 'none',
                'width': '50%',
                'height': '100%',
                'overflowY': 'auto',
                'borderLeft': '1px solid #ccc',
                'padding': '16px',
                'boxSizing': 'border-box',
                'background': 'white',
            }
        ),
    ], style={'display': 'flex', 'height': 'calc(100vh - 200px)'}),
])


@callback(
    Output('cytoscape-two-nodes', 'elements'),
    Output('cytoscape-two-nodes', 'style'),
    Output('results-pane', 'children'),
    Output('results-pane', 'style'),
    Input('search-button', 'n_clicks'),
    State('search-input', 'value'),
    prevent_initial_call=True,
)
def run_search(_n_clicks, query):
    results = mock_search(query or '', {})

    elements = [
        {'data': {'id': '__query__', 'label': query or '(vide)'}, 'position': {'x': 200, 'y': 200}},
        {'data': {'id': '__count__', 'label': f'{len(results)} résultats'}, 'position': {'x': 200, 'y': 320}},
        {'data': {'source': '__query__', 'target': '__count__'}},
    ]

    items = [
        html.Div([
            html.Strong(doc.author or '—'),
            html.P(doc.text, style={'margin': '4px 0 0', 'fontSize': '13px', 'color': '#555'}),
        ], style={'padding': '10px 0', 'borderBottom': '1px solid #eee'})
        for doc in results
    ]

    pane_style = {
        'display': 'block',
        'width': '50%',
        'height': '100%',
        'overflowY': 'auto',
        'borderLeft': '1px solid #ccc',
        'padding': '16px',
        'boxSizing': 'border-box',
        'background': 'white',
    }

    cyto_style = {'width': '50%', 'height': '100%'}

    return elements, cyto_style, items, pane_style


if __name__ == "__main__":
    app.run(debug=True)