"""Filtro descrittivo di qualità e rispetto del budget sui profili finali."""


def feasible(report):
    result = []
    for group,item in report["ALL"].items():
        if (item["mean"]["met"]>=.8 and item["delta"]["global_mse"][0]<=.002
                and item["delta"]["quality"][0]>=-.01
                and all(report[f][group]["delta"]["before"][0]<=.005 for f in ("STR","IID"))):
            result.append(group)
    return result
