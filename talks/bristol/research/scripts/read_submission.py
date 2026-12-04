"""Extract the figures' reported values from the final submitted LaTeX tables."""
import argparse
import csv
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def write_table(name, fields, rows):
    with (ROOT / "data" / name).open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(fields)
        writer.writerows(rows)

def extract_inventory(text, count):
    rows = []
    block = []
    for line in text.splitlines():
        if not line.rstrip("*").endswith("\\\\") or " & " not in line:
            continue
        cells = line.rstrip("*").removesuffix("\\\\").split(" & ")
        if len(cells) != (5 if count == 13 else 7):
            continue
        if cells[1] == "TCKF":
            block = []
        if not re.fullmatch(r"\d+\.\d+", cells[2]):
            continue
        block.append([cells[1], *(s.replace(",", "") for s in cells[2:])])
        policy = re.search(r"\\multirow\{-(\d+)\}.*?\\arraybackslash (.*?)\}",cells[0])
        if policy and int(policy[1]) == count:
            assert len(block) == count and block[0][0] == "TCKF"
            rows.extend([[policy[2], *r] for r in block])
            block = []
    assert len(rows) == count * 8
    return rows

def main(folder):
    companion = (folder / "E-companion.tex").read_text(encoding="utf-8-sig")
    write_table("inventory_results.csv",["policy","model","csl","lost_demand","opening_mos","relative_mcpr_loss","proxy_value"],extract_inventory(companion,16))
    write_table("numerical_inventory_results.csv",["policy","model","csl","lost_demand","avg_inventory"],extract_inventory(companion,13))
    manuscript = (folder / "Main-Paper.tex").read_text(encoding="utf-8-sig")
    scores = []
    for label,setting in [("tbl-num_fc_acc_wp2","Numerical"),("tbl-fc_acc_wp2","Empirical")]:
        table = manuscript.split("\\caption{\\label{"+label+"}",1)[1].split("\\bottomrule",1)[0]
        for line in table.splitlines():
            cells = re.sub(r"\\textbf\{(.*?)\}",r"\1",line).removesuffix("\\\\").split(" & ")
            if len(cells)==7 and re.fullmatch(r"-?\d+\.\d+",cells[1]):
                scores.append([setting,cells[0],cells[4]])
    assert len(scores)==28
    write_table("q90_forecast_skill.csv",["experiment","model","q90_skill"],scores)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("final_submission",type=Path)
    main(parser.parse_args().final_submission)

