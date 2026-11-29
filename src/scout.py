"""Scout threads share the process-wide request budget and write isolated reports."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from check_ready import ensure_ready
from discover import discover, skipped_companies
from load_config import load_json, load_simple_yaml
from names import SCOUTS
from places import scouts_for
from state import write_json
from employers import load_discovery,merge_sources

ROOT = Path(__file__).resolve().parents[1]
RULES = {name: ROOT/'config'/('rules.worldwide.yaml' if name == 'worldwide' else 'rules.relocation.yaml')
         for name in SCOUTS}


def scout_plan(preferences):
    # Remy's wider relocation route starts from existing verified public boards;
    # public-search imports add employers for countries outside regional groups.
    return [(name, ROOT/'config/sources'/f'{"worldwide" if name == "relocation" else name}.yaml', RULES[name])
            for name in scouts_for(preferences)]


def run_scouts(preferences, out_dir, roles_path=None, discovery_path=None):
    plan = scout_plan(preferences)
    if not plan:
        raise ValueError('No scout covers these preferences. Add supported sources before searching.')
    skip = skipped_companies(roles_path) if roles_path else set()
    discovery=load_discovery(discovery_path or ROOT/'data/employer-discovery.json')
    def run_one(item):
        name, sources, rules = item
        print(f'{SCOUTS[name]} searching {name}', flush=True)
        seeds=load_simple_yaml(sources)
        expanded=merge_sources(seeds,discovery['boards'],name)
        payload = discover(expanded, load_simple_yaml(rules), preferences, skip)
        payload['market_discovery']=dict(discovery['market_discovery'],added_boards=sum(len(v) for v in expanded.values())-sum(len(v) for v in seeds.values()))
        payload['scout'] = name
        write_json(Path(out_dir)/f'scout-{name}.json', payload)
        print(f"{SCOUTS[name]} coverage {payload['coverage']} candidates {payload['count']}", flush=True)
        return payload
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(run_one, plan))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir', type=Path, default=ROOT/'data')
    args = parser.parse_args()
    ensure_ready(ROOT)
    reports = run_scouts(load_json(ROOT/'data/preferences.json'), args.out_dir, ROOT/'data/roles.json')
    return 0 if any(r['coverage']['healthy'] for r in reports) else 1


if __name__ == '__main__':
    raise SystemExit(main())
