Data are, for the most part, contained within the appropriate folders. There are many jsons in the main folder that represent various results. They remain in the main folder so Full Analysis.ipynb continues to function. To replicate results with data, simply enter the State and Perspective into the second cell in Full Analysis.ipynb and run all. If you want to check Tennessee, repaired should be set to 'rdh' as the Precinct Data taken directly from the Redistricting Data Hub required no modification. 

markov_utils.py contains helper functions including data loading. 

aggressive optimization.py contains MCMC optimizer code.

markov chain.py contains MCMC ensemble generation coded.
Seperate files for Florida exist due to the necessity of island connection directly on the dual graph.

Vote Counting.py counts votes for an ensemble.

Results.txt contains results.

Other .ipynb contain various debugging code.

The Old folder contains notebooks that were later converted using nbconvert to .py scripts for easier simultaneous chain running. Cell labels within the scripts are artifacts of that.

Data is not contained in the repo due to github upload limits.