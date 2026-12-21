import os, sys, copy, pickle, base64, io
import orangecanvas.scheme.readwrite as rw

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) # tp-mlops
fraude_ows = os.path.join(base_dir, 'workflows', 'fraude-tp5.ows')

with open(fraude_ows, 'rb') as f:
    tp5 = rw.parse_ows_stream(f)

# Clone file properties for transactions
node0_data_b64 = tp5.nodes[0].data.data

# Create file properties for benali.csv
benali_props = pickle.loads(base64.b64decode(node0_data_b64))
benali_path = copy.deepcopy(benali_props['recent_paths'][0])
benali_path.abspath = os.path.join(base_dir, 'data', 'benali.csv').replace('\\', '/')
benali_props['recent_paths'] = [benali_path]
benali_data_b64 = base64.b64encode(pickle.dumps(benali_props)).decode('ascii')

xml_content = f'''<?xml version='1.0' encoding='utf-8'?>
<scheme version="2.0" title="TP8 Explications" description="Explications SHAP et ICE Mme Benali">
\t<nodes>
\t\t<node id="0" name="File" qualified_name="Orange.widgets.data.owfile.OWFile" project_name="Orange3" version="" title="File (Transactions)" position="(-100.0, 50.0)" />
\t\t<node id="1" name="Data Sampler" qualified_name="Orange.widgets.data.owdatasampler.OWDataSampler" project_name="Orange3" version="" title="Data Sampler" position="(150.0, 50.0)" />
\t\t<node id="2" name="Random Forest" qualified_name="Orange.widgets.model.owrandomforest.OWRandomForest" project_name="Orange3" version="" title="Random Forest" position="(380.0, 50.0)" />
\t\t<node id="3" name="Feature Importance" qualified_name="orangecontrib.explain.widgets.owpermutationimportance.OWPermutationImportance" project_name="orange3-explain" version="" title="Feature Importance" position="(680.0, -100.0)" />
\t\t<node id="4" name="Explain Model" qualified_name="orangecontrib.explain.widgets.owexplainmodel.OWExplainModel" project_name="orange3-explain" version="" title="Explain Model" position="(680.0, 20.0)" />
\t\t<node id="5" name="ICE" qualified_name="orangecontrib.explain.widgets.owice.OWICE" project_name="orange3-explain" version="" title="ICE" position="(680.0, 140.0)" />
\t\t<node id="6" name="File" qualified_name="Orange.widgets.data.owfile.OWFile" project_name="Orange3" version="" title="File (Benali)" position="(380.0, 270.0)" />
\t\t<node id="7" name="Explain Prediction" qualified_name="orangecontrib.explain.widgets.owexplainprediction.OWExplainPrediction" project_name="orange3-explain" version="" title="Explain Prediction" position="(680.0, 260.0)" />
\t</nodes>
\t<links>
\t\t<link id="0" source_node_id="0" sink_node_id="1" source_channel="Data" sink_channel="Data" enabled="true" source_channel_id="data" sink_channel_id="data" />
\t\t<link id="1" source_node_id="1" sink_node_id="2" source_channel="Data Sample" sink_channel="Data" enabled="true" source_channel_id="data_sample" sink_channel_id="data" />
\t\t<link id="2" source_node_id="2" sink_node_id="3" source_channel="Model" sink_channel="Model" enabled="true" source_channel_id="model" sink_channel_id="model" />
\t\t<link id="3" source_node_id="1" sink_node_id="3" source_channel="Remaining Data" sink_channel="Data" enabled="true" source_channel_id="remaining_data" sink_channel_id="data" />
\t\t<link id="4" source_node_id="2" sink_node_id="4" source_channel="Model" sink_channel="Model" enabled="true" source_channel_id="model" sink_channel_id="model" />
\t\t<link id="5" source_node_id="1" sink_node_id="4" source_channel="Remaining Data" sink_channel="Data" enabled="true" source_channel_id="remaining_data" sink_channel_id="data" />
\t\t<link id="6" source_node_id="2" sink_node_id="5" source_channel="Model" sink_channel="Model" enabled="true" source_channel_id="model" sink_channel_id="model" />
\t\t<link id="7" source_node_id="1" sink_node_id="5" source_channel="Remaining Data" sink_channel="Data" enabled="true" source_channel_id="remaining_data" sink_channel_id="data" />
\t\t<link id="8" source_node_id="2" sink_node_id="7" source_channel="Model" sink_channel="Model" enabled="true" source_channel_id="model" sink_channel_id="model" />
\t\t<link id="9" source_node_id="1" sink_node_id="7" source_channel="Data Sample" sink_channel="Background Data" enabled="true" source_channel_id="data_sample" sink_channel_id="background_data" />
\t\t<link id="10" source_node_id="6" sink_node_id="7" source_channel="Data" sink_channel="Data" enabled="true" source_channel_id="data" sink_channel_id="data" />
\t</links>
\t<annotations />
\t<thumbnail />
\t<node_properties>
\t\t<properties node_id="0" format="pickle">{node0_data_b64}</properties>
\t\t<properties node_id="1" format="literal">{{'sampleSizePercentage': 75, 'stratify': True, 'use_seed': True, '__version__': 2}}</properties>
\t\t<properties node_id="2" format="literal">{{'n_estimators': 100, 'use_random_state': True, '__version__': 1}}</properties>
\t\t<properties node_id="3" format="literal">{{'n_repeats': 5, '__version__': 1}}</properties>
\t\t<properties node_id="4" format="literal">{{'target_index': 1, 'show_legend': True, '__version__': 1}}</properties>
\t\t<properties node_id="5" format="literal">{{'target_index': 1, 'centered': True, 'show_mean': True, '__version__': 1}}</properties>
\t\t<properties node_id="6" format="pickle">{benali_data_b64}</properties>
\t\t<properties node_id="7" format="literal">{{'target_index': 1, '__version__': 1}}</properties>
\t</node_properties>
\t<session_state>
\t\t<window_groups />
\t</session_state>
</scheme>'''

parsed = rw.parse_ows_stream(io.BytesIO(xml_content.encode('utf-8')))
print('Parsed successfully!')
print('Nodes:', [n.title for n in parsed.nodes])
print('Links count:', len(parsed.links))

out1 = os.path.join(base_dir, 'workflows', 'explication-tp8.ows')
with open(out1, 'w', encoding='utf-8') as f:
    f.write(xml_content)

out2 = os.path.join(os.path.dirname(base_dir), 'tp8', 'explication-tp8.ows')
with open(out2, 'w', encoding='utf-8') as f2:
    f2.write(xml_content)

print(f'Saved: {out1}')
print(f'Saved: {out2}')
