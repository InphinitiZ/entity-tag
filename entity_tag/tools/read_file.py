import os


def read_file(path: str, skill_dirs: list[str]) -> str:
    """Read a file, resolving relative paths against skill directories.

    Security: only allows reading files under the given skill directories.
    """
    # If it's an absolute path, check it's under a skill dir
    abs_path = os.path.abspath(path)

    # Try resolving relative path against each skill dir
    if not os.path.isabs(path):
        for skill_dir in skill_dirs:
            candidate = os.path.abspath(os.path.join(skill_dir, path))
            if os.path.isfile(candidate):
                abs_path = candidate
                break

    # Security check: must be under one of the skill dirs
    allowed = False
    for skill_dir in skill_dirs:
        skill_abs = os.path.abspath(skill_dir)
        if abs_path.startswith(skill_abs + os.sep) or abs_path == skill_abs:
            allowed = True
            break

    if not allowed:
        return f"Error: access denied. Path '{path}' is not under any skill directory."

    if not os.path.isfile(abs_path):
        return f"Error: file not found: {abs_path}"

    try:
        with open(abs_path) as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {e}"
