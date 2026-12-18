#!/usr/bin/env python
# coding: utf-8

# In[1]:

print('Loading libraries...')
from binary_ensemble import BendlEncoder, compress_stream
import geopandas as gpd
import maup

from gerrychain import Graph, Partition, MarkovChain, updaters, constraints
from gerrychain.proposals import ReCom
from gerrychain.constraints import within_percent_of_ideal_population
from gerrychain.optimization import SingleMetricOptimizer

import progressbar
from progressbar.terminal import ColorGradient, colors
from progressbar.widgets import TGradientColors

from pathlib import Path

import json
import numpy as np
import pandas as pd

import sys

import markov_utils as mu


# In[84]:


name = sys.argv[1].upper()

districts = int(sys.argv[2])
steps = 100000
eps = 0.05

dem = sys.argv[3].upper() == "DEM"

# In[4]:

print('Loading data...')
## Load data
# Precinct data (repaired)
gdf = mu.load_full_data(name, sys.argv[4].lower())

gdf["votes_total"] = gdf["votes_dem"] + gdf["votes_rep"]
# In[87]:


graph = Graph.from_geodataframe(gdf)


# In[88]:

print('Creating chain...')
chain_updaters = {
    "population": updaters.Tally("POP", alias="population"),
    "votes_dem": updaters.Tally("votes_dem"),
    "votes_rep": updaters.Tally("votes_rep"),
    "votes_total": updaters.Tally("votes_total")
}


# In[89]:

# Can simply start from the current plan
# Load current plan
# Can simply start from the current plan
# Load current plan
filename = mu.current_plan_filename(name)
current_plan = gpd.read_file(filename).to_crs(gdf.crs)

current_assignment = maup.assign(gdf, current_plan)
series = pd.Series(current_assignment, index=pd.Index(graph.nodes))

initial_partition = Partition(
    graph=graph, 
    assignment=series,
    updaters = chain_updaters
) 


# initial_partition = Partition.from_random_assignment(
#     graph=graph, 
#     n_parts=districts, 
#     epsilon=eps,
#     pop_col="POP", 
#     updaters = chain_updaters,
#     rng=2026 
# ) 


# In[90]:


ideal_pop = sum(initial_partition["population"].values()) / len(initial_partition)
proposal_fn = ReCom.district_pairs_mst(
    pop_col = "POP", # The name of our total population attribute in the graph
    pop_target = ideal_pop, # the ideal population for each district, which we calculated above
    epsilon = eps # the population tolerance - from NYT for fun
)


# In[91]:


chain_constraints = constraints.within_percent_of_ideal_population(initial_partition, eps)


# In[92]:

"""
Change to be from a partition

Take noise as input? - prob regenerate each time
Start as a seed, add 1 each time perhaps
Seed as input?


"""
def optim_func(partition):

    dem_votes = np.repeat(np.array([list(partition["votes_dem"].values())], dtype='float'), 10000, axis=0)
    tot_votes = np.repeat(np.array([list(partition["votes_total"].values())], dtype='float'), 10000, axis=0)
    rep_votes = np.repeat(np.array([list(partition["votes_rep"].values())], dtype='float'), 10000, axis=0)
    
    # Equalize:
    dem_votes += 0.0075 * tot_votes
    rep_votes -= 0.0075 * tot_votes
    
    rand = np.random.default_rng(seed=2026)

    noise_b = rand.normal(loc=0.03, scale=0.015, size=dem_votes.shape) * (dem_votes + rep_votes)
    blue_swing_trials = np.sum(dem_votes + noise_b >= rep_votes - noise_b, axis=1)

    noise_r = rand.normal(loc=0.03, scale=0.015, size=dem_votes.shape) * (dem_votes + rep_votes)
    red_swing_trials = np.sum(dem_votes - noise_r >= rep_votes + noise_r, axis=1)
    
    # blue_swing_trials = np.zeros(1000)
    # red_swing_trials = np.zeros(1000)
    # for i in range(500):
    #     noise = rand.normal(loc=0.06, scale=0.03, size=dem_votes.shape) * (dem_votes + rep_votes)
    #     new_blue_swing_dem = dem_votes + noise
    #     new_blue_swing_rep = rep_votes - noise
    #     seats = new_blue_swing_dem >= new_blue_swing_rep
    #     blue_swing_trials[i] = np.sum(seats)

    #     noise = rand.normal(loc=0.06, scale=0.03, size=dem_votes.shape) * (dem_votes + rep_votes)
    #     new_red_swing_dem = dem_votes - noise
    #     new_red_swing_rep = rep_votes + noise
    #     seats = new_red_swing_dem >= new_red_swing_rep
    #     red_swing_trials[i] = np.sum(seats)
        
    seats = .5 * np.sum(dem_votes[0] >= rep_votes[0]) + .25 * np.mean(blue_swing_trials) + .25 * np.mean(red_swing_trials)
    
    return seats

    
w_optimizer = SingleMetricOptimizer(
    proposal_fn=proposal_fn,
    initial_state=initial_partition,
    optimization_metric_fn=optim_func,
    constraints=chain_constraints,
    maximize=dem,
    rng=2026,
)


# In[93]:


# We want to save the max seats and the max seats plan, which is tracked automagically by the chain
with progressbar.ProgressBar(max_value=steps, 
                             prefix='Build ', 
                             redirect_stdout=True, 
                             gradient_colors=TGradientColors(fg=ColorGradient(colors.deep_sky_blue1, colors.fuchsia), 
                                                             bg=None)) as bar:
    for i, partition in enumerate(
        w_optimizer.short_bursts(10, steps // 10, with_progress_bar=False)
    ):
        
        print(w_optimizer.score_fn(partition))
        bar.update(i + 1)

# Save the bits: 
data = {
    "optimized_partition_assignment": w_optimizer.best_part.assignment.to_dict(),
    "score": float(w_optimizer.best_score)
}

with open(f"{name}_gerrymandered_planNEW10k{sys.argv[3].upper()}.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=4)


# # Three ways to do it:
# 
# ## Short Bursts
# ```
# for part in optimizer.short_bursts(burst_length, num_bursts, with_progress_bar=False):
#    pass
# ```
# 
# ## Simulated Annealing
# ```
# for part in optimizer.simulated_annealing(
#         steps,
#         optimizer.jumpcycle_beta_function(200, 800),
#         beta_magnitude=1,
#         with_progress_bar=False,
# ):
#     pass
# ```
# 
# ## Tilted Runs
# ```
# for part in optimizer.tilted_run(steps, p=0.125, with_progress_bar=False):
#     pass
# ```

# In[ ]:





# In[41]:


# g = Graph.from_json(f"{name}_gerrymandered_graph.geojson")


# In[60]:


# with open(f"{name}_gerrymandered_plan.json", "r", encoding="utf-8") as file:
#   a = json.load(file)


# # In[61]:


# import pandas as pd
# a = a["optimized_partition_assignment"]
# b = pd.DataFrame.from_dict(a, orient="index", columns=['a'])
# b.index = b.index.astype(int)
# gdf["t"] = b["a"].sort_index()


# In[79]:





# In[46]:





# In[63]:





# In[77]:





# In[ ]:




