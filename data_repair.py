#!/usr/bin/env python
# coding: utf-8

# In[1]:


import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import maup
from gerrychain import Graph

import sys

import markov_utils as mu


# In[6]:


name = sys.argv[1].upper()
nm = mu.load_gdf(name, 'rdh')


crs = mu.crs(name)
nm = nm.to_crs(crs)



try:
    maup.doctor(nm)
except Exception as e:
    print(e)


# In[15]:


# Get the rows of the data frame with invalid geometries
invalid_geoms = ~nm['geometry'].is_valid
invalid_geom_rows = nm[invalid_geoms] # this only keeps rows where invalid_geoms is true
print(invalid_geom_rows)
print("Number of invalid geometries: ", len(invalid_geom_rows))


# In[11]:


# Repair invalid geometries using buffer
print("Buffer 0 ing")
nm.loc[~nm['geometry'].is_valid, 'geometry'] = nm.loc[~nm['geometry'].is_valid, 'geometry'].buffer(0)


# In[12]:


invalid_geoms2 =  ~nm['geometry'].is_valid
invalid_geom_rows2 = nm[invalid_geoms2]
invalid_geom_rows2


# In[72]:

try:
    maup.doctor(nm)
except Exception as e:
    print(e)

# In[20]:


counties = gpd.read_file("Counties/tl_2024_us_county.shp")
counties = counties.to_crs(crs)


# In[ ]:


nm_repaired = maup.smart_repair(nm, nest_within_regions=counties)


# In[74]:

try:
    maup.doctor(nm_repaired)
except Exception as e:
    print(e)

# In[75]:



# In[81]:

try:
    a_graph = Graph.from_geodataframe(nm_repaired)
    print("Graph success")
except Exception as e:
    print(e)
    
nm_repaired.to_file(f"Repaired Data/{name.upper()}_repaired.geojson")


