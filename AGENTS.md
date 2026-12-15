# Roblox DevFlow repository

For installation and maintenance requests follow INSTALL.md. The user-level installer is separate from project onboarding. Never modify a game to install the skill.

For repository development keep the root discovery instructions distinct from the operational skill under skills/roblox-devflow. Run `python3 -m unittest discover -s tests -v`; run `python3 installer/package.py` with Rojo on PATH to build a release. Do not include machine data, private game IDs or example credentials.
