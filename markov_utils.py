#!/usr/bin/env python
# coding: utf-8

import geopandas as gpd
import maup
import progressbar
import numpy as np

from pathlib import Path

def crs(name):
    name = name.upper()
    match name:
        case "OR":
            return "EPSG:2269"
        case "TN":
            return "EPSG:32616"
        case "NC":
            return "EPSG:2264"
        case "FL":
            return "EPSG:2237"
        case "NM":
            return "EPSG:2259"
        case "TX":
            return "ESRI:102603"
        case "GA":
            return "EPSG:26967"
        case "IL":
            return "EPSG:26916"
        case "AZ":
            return "EPSG:26912"

    raise Exception(f"Unrecognized name {name}")

def pfilename(name, pdir='repaired'):
    if pdir.lower() == "rdh":
        name = f'Precinct Data (RDH)/{name.upper()}/{name.lower()}_2024_gen_all_prec/{name.lower()}_2024_gen_all_prec.shp'
    elif pdir.lower() == "repaired":
        name = f'Repaired Data/{name}_repaired.geojson'
    else:
        raise Exception('pdir must be rdh or repaired')

    return name

def bfilename(name):
    directory = Path(f'Block Data/{name.upper()}')
    filename = next((f for f in directory.rglob("*.shp")), None)
    return filename

def current_plan_filename(name):
    directory = Path(f'Current Plans/{name.upper()}')
    filename = next((f for f in directory.rglob("*.shp")), None)
    return filename

## Load data
def load_gdf(name, pdir='repaired'):
    # Precinct data (repaired)
    gdf = gpd.read_file(pfilename(name, pdir))
    
    gdf = gdf[['UNIQUE_ID', 'COUNTYFP', 'G24PREDHAR', 'G24PRERTRU', 'geometry']]

    return gdf
    

def load_gdfb(name):
    gdfb = gpd.read_file(bfilename(name))

    return gdfb
    

def load_full_data(name, pdir):

    gdf = load_gdf(name, pdir)

    gdfb = load_gdfb(name)
    
    # Convert crs
    gdf = gdf.to_crs(crs(name))
    gdfb = gdfb.to_crs(crs(name))
    
    # Create assignment
    assignment = maup.assign(gdfb, gdf)
    
    # Add population to precinct data
    gdf["POP"] = gdfb["POP20"].groupby(assignment).sum()

    # Some manual bootstrapping code to make Georgia work nicer
    if name.upper() == "GA" or name.upper() == "IL":
        gdf = gdf.fillna(0)
    
    gdf = gdf.rename(columns={'G24PREDHAR': 'votes_dem', 'G24PRERTRU': 'votes_rep'})

    return gdf

def calc_ensemble_seats(votes_df, p, rng=2026, num_plans=10000):

    dem_votes = np.repeat([np.vstack(votes_df.groupby('plan')['votes_dem'].apply(np.array), dtype='float')], num_plans, axis=0)
    rep_votes = np.repeat([np.vstack(votes_df.groupby('plan')['votes_rep'].apply(np.array), dtype='float')], num_plans, axis=0)
    tot_votes = dem_votes + rep_votes

    dem_votes += 0.0075 * tot_votes
    rep_votes -= 0.0075 * tot_votes

    rand = np.random.default_rng(seed=rng)

    # Blue swing
    noise_b = rand.normal(loc=0.03, scale=0.015, size=dem_votes.shape) * (dem_votes + rep_votes)
    blue_swing_trials = np.sum(p * (dem_votes + noise_b) >= p * (rep_votes - noise_b), axis=2)

    # Red swing
    noise_r = rand.normal(loc=0.03, scale=0.015, size=dem_votes.shape) * (dem_votes + rep_votes)
    red_swing_trials = np.sum(p * (dem_votes - noise_r) >= p * (rep_votes + noise_r), axis=2)

    seats = .5 * np.mean(np.sum(p * dem_votes >= p * rep_votes, axis=2)) + .25 * np.mean(blue_swing_trials) + .25 * np.mean(red_swing_trials)

    
    return seats


def calc_real_map_seats(votes_df, p, rng=2026):
    
    dem_votes = np.repeat([votes_df['votes_dem'].to_numpy(dtype='float')], 10000, axis=0)
    rep_votes = np.repeat([votes_df['votes_rep'].to_numpy(dtype='float')], 10000, axis=0)
    tot_votes = dem_votes + rep_votes
        
    # Equalize national margin: subtract 1.5% from REP votes, add to DEM votes
    dem_votes += 0.0075 * tot_votes
    rep_votes -= 0.0075 * tot_votes

    rand = np.random.default_rng(seed=rng)

    # Blue swing
    noise_b = rand.normal(loc=0.03, scale=0.015, size=dem_votes.shape) * (dem_votes + rep_votes)
    blue_swing_trials = np.sum(p * (dem_votes + noise_b) >= p * (rep_votes - noise_b), axis=1)

    # Red swing
    noise_r = rand.normal(loc=0.03, scale=0.015, size=dem_votes.shape) * (dem_votes + rep_votes)
    red_swing_trials = np.sum(p * (dem_votes - noise_r) >= p * (rep_votes + noise_r), axis=1)

    seats = .5 * np.sum(p * (dem_votes[0]) >= p * (rep_votes[0])) + .25 * np.mean(blue_swing_trials) + .25 * np.mean(red_swing_trials)

    return seats