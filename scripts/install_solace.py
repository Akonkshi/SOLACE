#! python3
"""Install SOLACE in Rhino 8: run this once.

In Rhino type   _-RunPythonScript   and pick this file
(or drag the file onto the Rhino window and choose "Run").

It adds two commands you can type from then on:
    SOLACE        one click: makes the layers, or analyses the plan you drew on them
    SolacePanel   the live version: SOLACE.gh with its sliders in Rhino's Remote Control Panel
They point at this folder, so keep the SOLACE_repo folder where it is (or run this again after moving it).
"""
import os

import Rhino

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
COMMANDS = {
    "SOLACE": os.path.join(HERE, "solace.py"),
    "SolacePanel": os.path.join(HERE, "solace_panel.py"),
}

aliases = Rhino.ApplicationSettings.CommandAliasList
for name, path in COMMANDS.items():
    macro = '! _-RunPythonScript "{}"'.format(path)
    if aliases.IsAlias(name):
        aliases.SetMacro(name, macro)
    else:
        aliases.Add(name, macro)
    print("SOLACE: added the command {}  ->  {}".format(name, path))

print("SOLACE is installed. Type SOLACE to start: it makes the five SOLACE layers; draw your plan on them "
      "and type SOLACE again. Type SolacePanel for live sliders.")
