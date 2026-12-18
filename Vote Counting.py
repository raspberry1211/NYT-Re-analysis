#!/usr/bin/env python
# coding: utf-8

# In[317]:


import numpy as np
from binary_ensemble import BendlDecoder, BendlEncoder
import markov_utils as mu
from gerrychain import Graph, Partition, updaters
import networkx as nx
import pandas as pd
import progressbar
import geopandas as gpd
import maup

import sys

# In[295]:


name = sys.argv[1]
perspective = sys.argv[2]
p = 1 if perspective == "DEM" else -1


# # Load Current Plan

repaired = 'repaired' if len(sys.argv) <= 3 else sys.argv[3].lower()
precincts = mu.load_gdf(name, repaired)


# # Load Ensemble

# In[306]:

# for rng in ['2026', '2030']:
for rng in ['2026',]:
    decoder = BendlDecoder(f"Finished Data/{name}_ensemble{rng}.bendl")    
    
    # # Analyze the ensemble
    
    # In[307]:
    
    print('Some ensemble stats:')
    print(len(decoder))                 # number of samples (expanded count)
    print(decoder.assignment_format())  # 'ben' or 'xben'
    print(decoder.asset_names())        # e.g. ['graph.json', 'metadata.json']
    print(decoder.read_metadata())
    print()


# In[308]:


    graph = decoder.read_graph()
    node_order = pd.Index(graph.nodes)


    # In[309]:


    # Create the sample of 5,000 plans
    rand = np.random.default_rng(seed=int(rng))
    sample_indices = rand.choice(
        # np.arange(50000, 100000),
        np.arange(50000, 60000),
        size=5000,
        replace=False
    )
    sample_indices.sort()


    
    
    
    plans_l = {'plan': [], 'district': [], 'votes_dem': [], 'votes_rep': []}

    for assignment, index in zip(progressbar.progressbar(decoder.subsample_indices(sample_indices)), sample_indices):
        seats = 0
        series = pd.Series(assignment, index=node_order)
    
        partition = Partition(graph, assignment=series, updaters={
            "votes_dem": updaters.Tally("votes_dem"),
            "votes_rep": updaters.Tally("votes_rep")
            # "votes_dem": updaters.Tally("G24PREDHAR", alias="votes_dem"),
            # "votes_rep": updaters.Tally("G24PRERTRU", alias="votes_rep")
        }
        )
    
        dem_votes = np.array(list(partition["votes_dem"].values()))
        rep_votes = np.array(list(partition["votes_rep"].values()))
    
    
        for i, (dem, rep) in enumerate(zip(dem_votes, rep_votes)):
            plans_l['plan'].append(index)
            plans_l['district'].append(i)
            plans_l['votes_dem'].append(dem)
            plans_l['votes_rep'].append(rep)
    


    tdf = pd.DataFrame(plans_l)





    tdf.to_json(f'Finished Data/{name}_plan_votes{rng}.json')

    print(f'Completed {rng}.')



