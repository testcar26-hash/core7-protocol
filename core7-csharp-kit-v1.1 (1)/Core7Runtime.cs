using System;
using System.Collections.Generic;
using System.Data;
using System.Diagnostics;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;
using System.Threading.Tasks;

namespace Core7
{
    public class Core7CSharpRuntime
    {
        public const int MAX_HISTORY = 50;
        public Dictionary<string, double> Memory { get; private set; }
        private readonly Dictionary<string, Func<double, double>> _extTools;
        private readonly LinkedList<Dictionary<string, double>> _history = new();
        private readonly Dictionary<string, Dictionary<string, double>> _branches = new();

        public Core7CSharpRuntime(
            Dictionary<string, double>? initialData = null,
            Dictionary<string, Func<double, double>>? extTools = null)
        {
            Memory = initialData != null
                ? new Dictionary<string, double>(initialData)
                : new Dictionary<string, double>();
            _extTools = extTools != null
                ? new Dictionary<string, Func<double, double>>(extTools)
                : new Dictionary<string, Func<double, double>>();
        }

        private double EvalExpr(string expr)
        {
            string processed = Regex.Replace(expr.Trim(), @"@ext\.([a-zA-Z_][a-zA-Z0-9_]*)\(([^)]*)\)", m =>
            {
                string fnName = m.Groups[1].Value;
                string argRaw = m.Groups[2].Value.Trim();
                double argVal = Memory.ContainsKey(argRaw)
                    ? Memory[argRaw]
                    : double.Parse(argRaw, CultureInfo.InvariantCulture);

                double res = _extTools.ContainsKey(fnName) ? _extTools[fnName](argVal) : 0.0;
                return res.ToString(CultureInfo.InvariantCulture);
            });

            foreach (var kv in Memory.OrderByDescending(k => k.Key.Length))
            {
                processed = Regex.Replace(
                    processed,
                    $@"\b{Regex.Escape(kv.Key)}\b",
                    kv.Value.ToString(CultureInfo.InvariantCulture)
                );
            }

            var table = new DataTable();
            object result = table.Compute(processed, string.Empty);
            return Convert.ToDouble(result, CultureInfo.InvariantCulture);
        }

        
        public void LoadStateFromJson(string json)
        {
            var data = System.Text.Json.JsonSerializer.Deserialize<Dictionary<string, double>>(json);
            if (data != null)
            {
                foreach (var kv in data) Memory[kv.Key] = kv.Value;
            }
        }

        public string ExportStateToJson()
        {
            return System.Text.Json.JsonSerializer.Serialize(Memory);
        }

        public Dictionary<string, double> Run(string script)
        {
            var rawLines = script.Split('\n')
                .Select(l => l.Trim())
                .Where(l => !string.IsNullOrEmpty(l))
                .ToList();

            List<int>? orderOverride = null;
            var cleanLines = new List<string>();

            foreach (var l in rawLines)
            {
                if (Regex.IsMatch(l, @"^#\d+(,\d+)*$"))
                {
                    orderOverride = l.Substring(1).Split(',').Select(x => int.Parse(x.Trim()) - 1).ToList();
                }
                else if (Regex.IsMatch(l, @"^#\d+-\d+:$"))
                {
                    continue;
                }
                else
                {
                    cleanLines.Add(l);
                }
            }

            if (orderOverride != null && orderOverride.Count != cleanLines.Count)
            {
                throw new InvalidOperationException(
                    $"QueueMismatchError: написано {cleanLines.Count} команд, а в очереди # указано {orderOverride.Count}!");
            }

            var execIndices = orderOverride ?? Enumerable.Range(0, cleanLines.Count).ToList();

            foreach (int idx in execIndices)
            {
                string line = cleanLines[idx];

                while (true)
                {
                    var mBranch = Regex.Match(line, @"^&(\d+):\s*(.*)");
                    if (mBranch.Success)
                    {
                        string bId = mBranch.Groups[1].Value;
                        if (!_branches.ContainsKey(bId))
                        {
                            _branches[bId] = new Dictionary<string, double>(Memory);
                        }
                        line = mBranch.Groups[2].Value.Trim();
                        Console.WriteLine($"🌿 [&{bId}] Ветка #{bId} -> {line}");
                        continue;
                    }

                    var mWeight = Regex.Match(line, @"^([><])(\d+):\s*(.*)");
                    if (mWeight.Success)
                    {
                        string sign = mWeight.Groups[1].Value;
                        int val = int.Parse(mWeight.Groups[2].Value);
                        line = mWeight.Groups[3].Value.Trim();

                        int units = sign == ">" ? val : 1;
                        var swThread = Stopwatch.StartNew();
                        Task.Run(() =>
                        {
                            double acc = 0;
                            for (long i = 0; i < units * 2_000_000L; i++) acc += i * 0.0001;
                        }).Wait();
                        swThread.Stop();
                        Console.WriteLine($"⚙️ [{sign}{val}] РЕАЛЬНЫЙ ПОТОК C# ({units} ед. бюджета) отработал за {swThread.Elapsed.TotalMilliseconds:F3} мс");
                        continue;
                    }
                    break;
                }

                var mTime = Regex.Match(line, @"^~(\d+)d$");
                if (mTime.Success)
                {
                    int steps = int.Parse(mTime.Groups[1].Value);
                    if (steps > MAX_HISTORY)
                    {
                        throw new OutOfMemoryException($"HistoryLimitError: откат на {steps} превышает лимит {MAX_HISTORY}!");
                    }

                    var swRollback = Stopwatch.StartNew();
                    for (int s = 0; s < steps && _history.Count > 0; s++)
                    {
                        if (s == steps - 1)
                        {
                            Memory = new Dictionary<string, double>(_history.Last!.Value);
                        }
                        _history.RemoveLast();
                    }
                    swRollback.Stop();
                    Console.WriteLine($"💥 [~{steps}d] ГЛУБОКИЙ ОТКАТ на {steps} шага за {swRollback.Elapsed.TotalMicroseconds:F3} мкс!");
                    continue;
                }

                if (_history.Count >= MAX_HISTORY) _history.RemoveFirst();
                _history.AddLast(new Dictionary<string, double>(Memory));

                var mMerge = Regex.Match(line, @"^\^(\d+)m$");
                if (mMerge.Success)
                {
                    string bId = mMerge.Groups[1].Value;
                    if (_branches.ContainsKey(bId))
                    {
                        var merged = new Dictionary<string, double>(_branches[bId]);
                        foreach (var kv in Memory) merged[kv.Key] = kv.Value;
                        Memory = merged;
                    }
                    Console.WriteLine($"🔀 [^{bId}m] СЛИЯНИЕ веток завершено!");
                    continue;
                }

                if (line.StartsWith("print("))
                {
                    Console.WriteLine($"📢 {line}");
                    continue;
                }

                int eq = line.IndexOf('=');
                if (eq != -1)
                {
                    string varName = line.Substring(0, eq).Trim();
                    string expr = line.Substring(eq + 1).Trim();
                    double val = EvalExpr(expr);
                    Memory[varName] = val;
                    Console.WriteLine($"📌 Шаг: {varName} = {val}");
                }
            }

            return Memory;
        }
    }
}
