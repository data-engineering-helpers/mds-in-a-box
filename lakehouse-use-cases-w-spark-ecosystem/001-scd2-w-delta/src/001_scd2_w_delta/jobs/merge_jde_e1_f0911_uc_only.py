#!/usr/bin/env python

try:
    from .merge_jde_e1_common import run_jde_e1_job
except ImportError:
    from merge_jde_e1_common import run_jde_e1_job


def main(argv: list[str] | None = None) -> None:
    run_jde_e1_job(job_name="merge_jde_e1_f0911_uc_only", argv=argv)


if __name__ == "__main__":
    main()
