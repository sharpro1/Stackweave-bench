"""Project model gateway settings. Secrets stay in an ignored local file or env."""

import os
import shlex
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class ModelConfig:
    base_url: str
    api_key: str = field(repr=False)
    provider: str = 'openai'
    credential_variable: str = 'OPENAI_API_KEY'

    def environment(self):
        env = os.environ.copy()
        if self.provider == 'anthropic':
            # Claude chooses among several authentication methods. Export only
            # the selected one, so a stale login/token cannot override this key.
            for name in ('ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN',
                         'CLAUDE_CODE_OAUTH_TOKEN', 'CLAUDE_FORCE_OAUTH',
                         'CLAUDE_CODE_USE_BEDROCK', 'AWS_BEARER_TOKEN_BEDROCK',
                         'CLAUDE_CODE_USE_VERTEX', 'CLAUDE_CODE_USE_FOUNDRY'):
                env.pop(name, None)
            env['ANTHROPIC_BASE_URL'] = self.base_url
            env[self.credential_variable] = self.api_key
        else:
            env.update(OPENAI_BASE_URL=self.base_url, OPENAI_API_KEY=self.api_key,
                       TRIAL_MODEL_BASE_URL=self.base_url, TRIAL_MODEL_API_KEY=self.api_key)
        return env


def load_model_config(path=None, *, provider='openai'):
    """Read literal KEY=value entries; do not source or expand shell commands.

    Process env wins over .env.local; provider-specific settings win within each.
    Claude can reuse the shared OpenAI key with its separate Anthropic endpoint.
    Errors contain only the line number or variable name, never secret values.
    """
    if provider not in ('openai', 'anthropic'):
        raise ValueError('Provider must be openai or anthropic')
    path = Path(path) if path is not None else PROJECT_ROOT / '.env.local'
    local = {}
    if path.is_file():
        for number, line in enumerate(path.read_text().splitlines(), 1):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if line.startswith('export '):
                line = line[7:].lstrip()
            name, separator, value = line.partition('=')
            if not separator:
                raise ValueError(f'Invalid local API setting on line {number}')
            try:
                words = shlex.split(value, comments=True)
            except ValueError:
                raise ValueError(f'Invalid local API setting on line {number}') from None
            if len(words) > 1:
                raise ValueError(f'Quote values containing spaces on line {number}')
            local[name.strip()] = words[0] if words else ''

    def setting(*names):
        for values in (os.environ, local):
            for name in names:
                if values.get(name):
                    return name, values[name]
        return names[0], ''

    if provider == 'anthropic':
        base_name = 'ANTHROPIC_BASE_URL'
        _, base_url = setting(base_name)
        key_name, api_key = setting('ANTHROPIC_AUTH_TOKEN', 'ANTHROPIC_API_KEY',
                                   'OPENAI_API_KEY', 'TRIAL_MODEL_API_KEY')
        credential_variable = (key_name if key_name.startswith('ANTHROPIC_')
                               else 'ANTHROPIC_AUTH_TOKEN')
    else:
        base_name = 'OPENAI_BASE_URL'
        _, base_url = setting(base_name, 'TRIAL_MODEL_BASE_URL')
        _, api_key = setting('OPENAI_API_KEY', 'TRIAL_MODEL_API_KEY')
        credential_variable = 'OPENAI_API_KEY'
    base_url = base_url.rstrip('/')
    try:
        url = urlsplit(base_url)
        valid_url = (url.scheme == 'https' and url.hostname and not url.username
                     and not url.password and not url.query and not url.fragment
                     and not any(c.isspace() for c in base_url))
        url.port  # Reject malformed ports without echoing the original value.
    except ValueError:
        valid_url = False
    if not valid_url:
        raise ValueError(f'Set a valid HTTPS {base_name} in .env.local or the environment')
    if not api_key or any(c.isspace() for c in api_key):
        raise ValueError(f'Set {credential_variable} in .env.local or the environment')
    return ModelConfig(base_url, api_key, provider, credential_variable)
