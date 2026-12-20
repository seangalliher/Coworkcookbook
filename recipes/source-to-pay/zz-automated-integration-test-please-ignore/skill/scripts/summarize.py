import csv


def total(path):
    with open(path, newline='') as fh:
        return sum(float(r['amount']) for r in csv.DictReader(fh))
