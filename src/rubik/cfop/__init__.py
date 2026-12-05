"""CFOP — the speedcubing method, as a step-by-step tutor.

Modules:

* :mod:`.pieces`     — tracking a few pieces; pattern databases for one step
* :mod:`.stages`     — goal predicates: cross, F2L, OLL, PLL
* :mod:`.cross`      — optimal cross with an exact distance table
* :mod:`.f2l`        — pair-by-pair F2L with IDA*
* :mod:`.algorithms` — the last-layer algorithm sets (2-look OLL, full PLL)
* :mod:`.last_layer` — recognising last-layer cases
* :mod:`.solver`     — the whole method with explanations
"""
