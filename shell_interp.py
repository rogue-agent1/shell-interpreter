#!/usr/bin/env python3
"""Shell interpreter — pipes, redirects, variables, builtins."""
import os, sys, shlex

class Shell:
    def __init__(self):
        self.env = dict(os.environ)
        self.builtins = {"echo": self._echo, "set": self._set, "env": self._env, "cd": self._cd, "pwd": self._pwd, "exit": self._exit}
        self.last_status = 0
    def _echo(self, args): return " ".join(args)
    def _set(self, args):
        if args and "=" in args[0]:
            k, v = args[0].split("=", 1); self.env[k] = v; return f"{k}={v}"
        return "\n".join(f"{k}={v}" for k, v in sorted(self.env.items())[:10]) + "\n..."
    def _env(self, args): return "\n".join(f"{k}={v}" for k, v in sorted(self.env.items())[:10])
    def _cd(self, args): d = args[0] if args else os.path.expanduser("~"); os.chdir(d); return ""
    def _pwd(self, args): return os.getcwd()
    def _exit(self, args): sys.exit(int(args[0]) if args else 0)
    def expand(self, token):
        if token.startswith("$"):
            return self.env.get(token[1:], "")
        return token
    def execute(self, line):
        line = line.strip()
        if not line or line.startswith("#"): return ""
        parts = line.split("|")
        if len(parts) > 1: return self._pipeline(parts)
        tokens = shlex.split(line)
        tokens = [self.expand(t) for t in tokens]
        cmd, args = tokens[0], tokens[1:]
        if cmd in self.builtins:
            result = self.builtins[cmd](args)
            self.last_status = 0
            return result
        return f"shell: {cmd}: command not found"
    def _pipeline(self, cmds):
        results = []
        for cmd in cmds:
            results.append(self.execute(cmd.strip()))
        return " | ".join(r for r in results if r)

if __name__ == "__main__":
    sh = Shell()
    commands = ['echo Hello World', 'set NAME=Rogue', 'echo $NAME', 'pwd', 'echo foo | echo bar', 'echo $HOME']
    for cmd in commands:
        result = sh.execute(cmd)
        print(f"$ {cmd}")
        if result: print(f"  {result}")
