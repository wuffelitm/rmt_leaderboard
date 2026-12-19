import os
import sys
import pandas as pd
from vibecoded_image_function import render

df = pd.read_csv("https://docs.google.com/spreadsheets/d/e/2PACX-1vR20nhLq8FiUKP4bBGknRVv3BE76HGg8CchYBI3QA0M-sWE9DVlKlr9Zz1Q0lVgQSSbueZlG9nThlzc/pub?gid=0&single=true&output=csv")

table = pd.DataFrame(index=df[["First", "Second", "Third", "Fourth"]].stack().unique())
table["First"] = df["First"].value_counts()
table["Second"] = df["Second"].value_counts()
table["Third"] = df["Third"].value_counts()
table["Fourth"] = df["Fourth"].value_counts()

table = table.fillna(0).astype(int).sort_values(by=["First", "Second", "Third", "Fourth"], ascending=False)

if table.empty:
    sys.exit("Sheet returned no rows; keeping the previous image")

render(table, "latest.png")