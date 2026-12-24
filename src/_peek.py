import pandas as pd
d = pd.read_csv(r"D:\机器学习项目\drone_rl\results\metrics\robust_results.csv")
print("scenarios:", list(dict.fromkeys(d.scenario)))
print("algos:", list(dict.fromkeys(d.algo)))
print("tasks:", list(dict.fromkeys(d.task)))
print(d.head(3).to_string())
