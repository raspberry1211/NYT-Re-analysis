#!/usr/bin/env python
# coding: utf-8

# python markov\ chain.py NAME NUM_DISTS RNG RDH/REPAIRED


from binary_ensemble import BendlEncoder, compress_stream
import geopandas as gpd
import maup

from gerrychain import Graph, Partition, MarkovChain, updaters
from gerrychain.proposals import ReCom
from gerrychain.constraints import within_percent_of_ideal_population

import progressbar

from pathlib import Path

import sys

import markov_utils as mu


# In[2]:


name = sys.argv[1].upper()

districts = int(sys.argv[2])
steps = 100000
eps = 0.05

rng = int(sys.argv[3])


# In[4]:


## Load data
# Precinct data (rdh)

rdh = sys.argv[4].lower() if len(sys.argv) > 4 else 'repaired'
gdf = mu.load_full_data(name, rdh)

# In[6]:


encoder = BendlEncoder(f"{name}_ensemble{rng}.bendl", overwrite=True)


# In[7]:


onegraph = Graph.from_geodataframe(gdf)
onegraph.to_json(f"Unordered Graphs/{name}_unorderedgraph{rng}.json")


# In[86]:


mlc_graph = encoder.add_graph(f"Unordered Graphs/{name}_unorderedgraph{rng}.json", sort="mlc")


# In[87]:


graph = Graph.from_networkx(mlc_graph)
node_order = list(graph.nodes)


# In[88]:


w_chain = MarkovChain(total_steps=steps, rng = rng)
chain_updaters = {
    "population": updaters.Tally("POP", alias="population")
}


# In[89]:


w_chain.initial_partition = Partition.from_random_assignment(
    graph=graph, 
    n_parts=districts, 
    epsilon=eps,
    pop_col="POP", 
    updaters = chain_updaters,
    rng=rng 
) 


# In[90]:


ideal_pop = sum(w_chain.initial_partition["population"].values()) / len(w_chain.initial_partition)
w_chain.proposal_fn = ReCom.district_pairs_mst(
    pop_col = "POP", # The name of our total population attribute in the graph
    pop_target = ideal_pop, # the ideal population for each district, which we calculated above
    epsilon = eps # the population tolerance - from NYT for fun
)


# In[91]:


encoder.add_metadata(
    {
        "state": name,
        "sampler": "ReCom",
        "epsilon": eps,
        "steps": steps,
        "node_order": "mlc",
    }
)

with encoder.ben_stream(variant="twodelta") as ensemble:  # twodelta suits ReCom chains
    with progressbar.ProgressBar(max_value=steps, prefix='Build ', redirect_stdout=True) as bar:
        for step, partition in enumerate(w_chain):
            series = partition.assignment.to_series()
            assignment = series.loc[node_order].astype(int).tolist()
            ensemble.write(assignment)
            bar.update(step + 1)


# In[92]:


compress_stream(f"{name}_ensemble{rng}.bendl", out_file=f"{name}_ensemble-archive{rng}.bendl", overwrite=True)


# In[ ]:





# In[ ]:





# In[ ]:




