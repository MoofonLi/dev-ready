Rules for this computer:

- Work only inside this folder. Other projects are running here: never stop, change, or connect to their containers, databases, images, volumes, or files, and never run a Docker prune.
- The usual ports are taken. Publish only host ports {port_first} to {port_last}, and serve the site at http://localhost:{port_first}.
- Start every image, container, network, and volume name with `{label}`.
- Install nothing on this computer itself. Packages inside this folder and inside Docker are fine.
- Never publish anything online.
- Nobody can answer questions. Decide for yourself and keep going until the work is finished.
