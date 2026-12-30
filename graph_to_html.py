"""Export GraphML to an interactive, offline HTML page.

Install the optional renderer with ``pip install pyvis``.
Run: python graph_to_html.py path/to/extracted_graph.graphml
"""

import argparse
import html
import json
from pathlib import Path

import networkx as nx


def graphml_to_html(graphml_path, html_path=None):
    """Convert a GraphML file to HTML and return its output Path.

    Defaults to the source filename with an .html suffix. JavaScript resources
    are embedded so the exported page can be opened without a web server.
    """
    from pyvis.network import Network

    source = Path(graphml_path)
    destination = Path(html_path) if html_path else source.with_suffix('.html')
    if destination.resolve() == source.resolve():
        raise ValueError('HTML output must not overwrite the source GraphML')
    graph = nx.read_graphml(source)
    network = Network(height='95vh', width='100%', directed=graph.is_directed(),
                      bgcolor='#f7f9fc', font_color='#172033',
                      cdn_resources='in_line')

    def tooltip(attributes):
        return '<br>'.join(
            f'{html.escape(str(key))}: {html.escape(str(value))}'
            for key, value in attributes.items()
        )

    metadata = {}
    for node, attributes in graph.nodes(data=True):
        metadata[str(node)] = {**attributes, 'id': str(node), 'degree': graph.degree(node)}
        network.add_node(str(node), label=str(attributes.get('label', node)),
                         group=str(attributes.get('entity_type', attributes.get('type', 'UNKNOWN'))),
                         title=tooltip({'id': node, **attributes}),
                         value=graph.degree(node))
    edge_metadata = {}
    for index, (source_id, target_id, attributes) in enumerate(graph.edges(data=True)):
        relation = next((attributes[key] for key in
                         ('rel', 'relation', 'predicate', 'type', 'label')
                         if attributes.get(key)), '')
        edge_metadata[str(index)] = {**attributes, 'source': str(source_id), 'target': str(target_id)}
        network.add_edge(str(source_id), str(target_id), id=str(index), label=str(relation),
                         title=tooltip(attributes))
    network.set_options(json.dumps({
        'interaction': {'hover': True, 'navigationButtons': True},
        'physics': {'stabilization': {'iterations': 200}},
        'edges': {'smooth': {'enabled': True, 'type': 'dynamic'}},
    }))
    destination.parent.mkdir(parents=True, exist_ok=True)
    # PyVis write_html uses the platform encoding (often GBK on Windows).
    page = network.generate_html(notebook=False)
    payload = json.dumps({'nodes': metadata, 'edges': edge_metadata}, ensure_ascii=True).replace('<', '\\u003c')
    explorer_path = Path(__file__).with_name('graph_explorer.html')
    if explorer_path.is_file():
        explorer = explorer_path.read_text(encoding='utf-8')
        page = page.replace('</body>', explorer.replace('__GRAPH_METADATA__', payload) + '</body>')
    destination.write_text(page, encoding='utf-8')
    return destination


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('graphml_path')
    parser.add_argument('-o', '--output', help='Output HTML path')
    args = parser.parse_args()
    print(graphml_to_html(args.graphml_path, args.output))
