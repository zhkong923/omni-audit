from pathlib import PureWindowsPath


def resolve_raw_log(recorded, run):
    """Relocate a frozen Windows raw-log path under an extracted run directory."""
    parts = PureWindowsPath(recorded).parts
    positions = [index for index, part in enumerate(parts) if part == run.name]
    if not positions:
        raise ValueError("raw log lacks its frozen run name")
    suffix = parts[positions[-1] + 1:]
    directory = "raw" if run.name in {
        "esc10_dev_v2", "esc10_motion_v1", "rqx_binding_local_v1", "rqx_windows_v1", "rqx_quarters_v1",
        "rqx_time_confirm_v1", "rqx_energy_v1",
        "pl_p_dev_v1", "pl_p_formal_v1", "pl_l_dev_v1", "pl_l_formal_v1"
    } else "raw_inference"
    if len(suffix) < 2 or suffix[0] != directory or any(x in (".", "..") for x in suffix):
        raise ValueError("raw log has unsafe or unexpected relative path")
    path = run.joinpath(*suffix).resolve()
    if not path.is_relative_to(run.resolve()):
        raise ValueError("raw log escaped its extracted run directory")
    return path
