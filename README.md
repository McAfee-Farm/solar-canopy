# McAfee farm solar canopy

CAD and structural design for a solar canopy.

## Dev container

    devpod up .

Then, inside the container:

    pytest                 # check the toolchain
    claude                 # Claude Code; the login is kept in a volume
    uv add <package>       # add a Python package

Run `devpod up . --recreate` after changing the Dockerfile.

CAD viewer, at http://localhost:3939/viewer:

    python -m ocp_viewer &
    python my_model.py     # calls: from ocp_viewer import show; show(part)

JupyterLab (open the 127.0.0.1 URL it prints):

    jupyter lab --no-browser
