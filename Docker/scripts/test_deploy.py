import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).with_name('deploy.sh')


class DeploymentTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.target = self.root / 'production'
        self.target.mkdir()
        (self.target / '.env').write_text('PRODUCTION_SECRET=keep-this\n')
        (self.target / 'docker-compose.yaml').write_text('previous compose\n')
        (self.target / 'keep.txt').write_text('persistent data\n')
        self.log = self.root / 'docker.jsonl'
        docker = self.root / 'docker'
        docker.write_text('''#!/usr/bin/env python3
import json, os, sys, time
args = sys.argv[1:]
with open(os.environ['DOCKER_TEST_LOG'], 'a') as log:
    log.write(json.dumps(args) + '\\n')
if args[:2] == ['container', 'inspect']:
    print('existing-wapi')
if args[0] == 'compose':
    with open(os.environ['DOCKER_TEST_LOG'] + '.project', 'a') as log:
        log.write(os.environ.get('COMPOSE_PROJECT_NAME', '') + '\\n')
if os.environ.get('DOCKER_TEST_FAIL') in args:
    sys.exit(1)
if args[0] == 'build':
    time.sleep(float(os.environ.get('DOCKER_TEST_BUILD_DELAY', '0')))
''')
        docker.chmod(0o755)
        self.env = {
            **os.environ,
            'PATH': f'{self.root}:{os.environ["PATH"]}',
            'DEPLOY_PATH': str(self.target),
            'WAPI_IMAGE': 'wapi-api:test-commit',
            'MANAGER_IMAGE': 'wapi-manager:test-commit',
            'DOCKER_TEST_LOG': str(self.log),
        }
        self.env.pop('DOCKER_TEST_FAIL', None)

    def deploy(self, fail=None):
        if fail:
            self.env['DOCKER_TEST_FAIL'] = fail
        return subprocess.run(['bash', str(SCRIPT)], env=self.env, capture_output=True, text=True)

    def commands(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.exists() else []

    def assert_preserved(self):
        self.assertEqual((self.target / '.env').read_text(), 'PRODUCTION_SECRET=keep-this\n')
        self.assertEqual((self.target / 'keep.txt').read_text(), 'persistent data\n')

    def test_deploys_built_commit_and_preserves_production_files(self):
        result = self.deploy()
        self.assertEqual(result.returncode, 0, result.stderr)
        commands = self.commands()
        builds = [args for args in commands if args[0] == 'build']
        self.assertEqual(len(builds), 2)
        self.assertIn('wapi-api:test-commit', builds[0])
        self.assertTrue(any(arg.endswith('/Docker/manager.Dockerfile') for arg in builds[1]))
        self.assertIn('wapi-manager:test-commit', builds[1])
        up = next(args for args in commands if 'up' in args)
        self.assertIn('--wait', up)
        self.assertIn('--no-build', up)
        self.assertEqual(up[-2:], ['api', 'frontend'])
        self.assertLess(commands.index(builds[-1]), commands.index(up))
        self.assertEqual(Path(str(self.log) + '.project').read_text().splitlines()[-1], 'existing-wapi')
        self.assertEqual(
            (self.target / 'docker-compose.yaml').read_bytes(),
            SCRIPT.parents[2].joinpath('docker-compose.yaml').read_bytes(),
        )
        self.assert_preserved()

    def test_missing_env_stops_before_docker(self):
        (self.target / '.env').unlink()
        self.assertNotEqual(self.deploy().returncode, 0)
        self.assertEqual(self.commands(), [])

    def test_defaults_to_local_images_for_manual_deploy(self):
        del self.env['WAPI_IMAGE']
        del self.env['MANAGER_IMAGE']
        result = self.deploy()
        self.assertEqual(result.returncode, 0, result.stderr)
        builds = [args for args in self.commands() if args[0] == 'build']
        self.assertIn('wapi-api:local', builds[0])
        self.assertIn('wapi-manager:local', builds[1])

    def test_exposes_api_and_manager_on_all_interfaces(self):
        compose = SCRIPT.parents[2].joinpath('docker-compose.yaml').read_text()
        self.assertIn('"8001:8080"', compose)
        self.assertIn('SERVER_PORT: "8080"', compose)
        self.assertIn('"3001:3000"', compose)
        self.assertNotIn('127.0.0.1:', compose)
        self.assertIn('CORS_ORIGIN: "*"', compose)
        self.assertIn('CORS_CREDENTIALS: "true"', compose)

    def test_manager_image_uses_node_serve_without_nginx(self):
        root = SCRIPT.parents[2]
        dockerfile = root.joinpath('Docker/manager.Dockerfile').read_text().lower()
        compose = root.joinpath('docker-compose.yaml').read_text()
        patch = root.joinpath('Docker/manager-source.patch').read_text()
        dockerignore = root.joinpath('.dockerignore').read_text()
        self.assertIn('npm run build', dockerfile)
        self.assertIn('"serve", "-s", "dist", "-l", "3000"', dockerfile)
        self.assertNotIn('nginx', dockerfile)
        self.assertIn('src/pages/instance/Chat/index.tsx', patch)
        self.assertIn('src/lib/queries/go/proxy/fetchProxy.ts', patch)
        self.assertIn('evolution-manager-v2/.docker', dockerignore)
        self.assertIn('"3001:3000"', compose)
        self.assertIn('healthcheck:', compose)

    def test_concurrent_deployments_build_and_replace_one_at_a_time(self):
        self.env['DOCKER_TEST_BUILD_DELAY'] = '0.5'
        processes = [subprocess.Popen(['bash', str(SCRIPT)], env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                     for _ in range(2)]
        for process in processes:
            _, error = process.communicate(timeout=15)
            self.assertEqual(process.returncode, 0, error.decode())
        stages = ['build' if args[0] == 'build' else 'up'
                  for args in self.commands() if args[0] == 'build' or 'up' in args]
        self.assertEqual(stages, ['build', 'build', 'up', 'build', 'build', 'up'])

    def test_preflight_or_build_failure_preserves_running_deployment(self):
        for stage in ['inspect', 'config', 'build']:
            with self.subTest(stage=stage):
                self.log.unlink(missing_ok=True)
                result = self.deploy(fail=stage)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(any('up' in args for args in self.commands()))
                self.assertEqual((self.target / 'docker-compose.yaml').read_text(), 'previous compose\n')
                self.assert_preserved()

    def test_unhealthy_deployment_fails_without_destructive_cleanup(self):
        self.assertNotEqual(self.deploy(fail='up').returncode, 0)
        self.assertFalse(any(token in args for args in self.commands() for token in ['down', 'prune', '--volumes']))
        self.assert_preserved()


if __name__ == '__main__':
    unittest.main()
