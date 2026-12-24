About this computer, from its owner:

- Work only inside {home}. Other projects are running here: never stop, change, or connect to their containers, databases, images, volumes, or files, and never run a Docker prune.
- The usual ports, such as 8000 and 8025, belong to other projects, so an answer there is not your site. Serve the site at http://localhost:{first} and publish its other ports from {first} to {last}. When a script has an option for the site's address, give it that one.
- Start every image you build, and every container, network, and volume name, with `{label}`. Use public images under their own names. Temporary copies that a tool starts for a test and removes again may pick their own names and any free port.
- Work only with this folder: the Desktop and the owner's other folders are closed to you.
- Install no programs on this computer. Packages inside the project folder and inside Docker are fine, and the usual download caches may be used.
- Never publish anything online.
