#!/usr/bin/env python3
"""shell_interp - Minimal shell interpreter."""
import argparse, os, sys, subprocess, re, shlex

class Shell:
    def __init__(self):
        self.env = dict(os.environ)
        self.env["SHELL"] = "minish"
        self.last_exit = 0
        self.aliases = {}
        self.history = []
    def expand_vars(self, s):
        def replace(m):
            name = m.group(1) or m.group(2)
            if name == "?": return str(self.last_exit)
            return self.env.get(name, "")
        return re.sub(r"\$\{(\w+)\}|\$(\w+)", replace, s)
    def parse_line(self, line):
        line = line.strip()
        if not line or line.startswith("#"): return
        self.history.append(line)
        # Variable assignment
        m = re.match(r"^(\w+)=(.*)", line)
        if m: self.env[m.group(1)] = self.expand_vars(m.group(2)); return
        line = self.expand_vars(line)
        # Alias expansion
        parts = line.split()
        if parts[0] in self.aliases:
            line = self.aliases[parts[0]] + " " + " ".join(parts[1:])
        # Pipes
        if "|" in line:
            cmds = [c.strip() for c in line.split("|")]
            self.run_pipeline(cmds)
            return
        # Redirects
        stdout_file = None; stdin_file = None; append = False
        if ">>" in line:
            parts = line.split(">>"); line = parts[0].strip()
            stdout_file = parts[1].strip(); append = True
        elif ">" in line:
            parts = line.split(">"); line = parts[0].strip()
            stdout_file = parts[1].strip()
        if "<" in line:
            parts = line.split("<"); line = parts[0].strip()
            stdin_file = parts[1].strip()
        self.run_cmd(line, stdout_file, stdin_file, append)
    def run_cmd(self, line, stdout_file=None, stdin_file=None, append=False):
        try: args = shlex.split(line)
        except: args = line.split()
        if not args: return
        cmd = args[0]
        # Builtins
        if cmd == "cd":
            path = args[1] if len(args) > 1 else os.path.expanduser("~")
            try: os.chdir(path); self.env["PWD"] = os.getcwd()
            except: print(f"cd: {path}: No such directory")
            return
        if cmd == "export":
            for a in args[1:]:
                if "=" in a: k,v = a.split("=",1); self.env[k] = v
            return
        if cmd == "alias":
            if len(args) < 2:
                for k,v in self.aliases.items(): print(f"alias {k}='{v}'")
            else:
                m = re.match(r"(\w+)=(.*)", args[1])
                if m: self.aliases[m.group(1)] = m.group(2).strip("'").strip('"')
            return
        if cmd == "history":
            for i, h in enumerate(self.history): print(f"  {i+1}  {h}")
            return
        if cmd == "echo": print(" ".join(args[1:])); return
        if cmd == "pwd": print(os.getcwd()); return
        if cmd == "exit": sys.exit(int(args[1]) if len(args) > 1 else 0)
        # External command
        try:
            stdin = open(stdin_file) if stdin_file else None
            if stdout_file:
                stdout = open(stdout_file, "a" if append else "w")
            else: stdout = None
            r = subprocess.run(args, env=self.env, stdin=stdin, stdout=stdout)
            self.last_exit = r.returncode
            if stdin: stdin.close()
            if stdout: stdout.close()
        except FileNotFoundError: print(f"minish: {cmd}: command not found"); self.last_exit = 127
        except Exception as e: print(f"minish: {e}"); self.last_exit = 1
    def run_pipeline(self, cmds):
        try:
            procs = []
            prev_stdout = None
            for i, cmd in enumerate(cmds):
                args = shlex.split(cmd)
                stdin = prev_stdout
                stdout = subprocess.PIPE if i < len(cmds)-1 else None
                p = subprocess.Popen(args, stdin=stdin, stdout=stdout, env=self.env)
                if prev_stdout: prev_stdout.close()
                prev_stdout = p.stdout
                procs.append(p)
            for p in procs: p.wait()
            self.last_exit = procs[-1].returncode
        except Exception as e: print(f"minish: {e}"); self.last_exit = 1

def main():
    p = argparse.ArgumentParser(description="Mini shell")
    p.add_argument("-c","--command", help="Execute command")
    p.add_argument("script", nargs="?")
    a = p.parse_args()
    shell = Shell()
    if a.command: shell.parse_line(a.command); return
    if a.script:
        with open(a.script) as f:
            for line in f: shell.parse_line(line.strip())
        return
    print("minish v1.0 (type 'exit' to quit)")
    while True:
        try:
            prompt = f"{os.path.basename(os.getcwd())}$ "
            line = input(prompt)
            shell.parse_line(line)
        except (EOFError, KeyboardInterrupt): print(); break

if __name__ == "__main__": main()
