
use std::collections::{BTreeMap, VecDeque};
use std::env;
use std::fs;
use std::process;
use std::thread;
use std::time::Instant;

const MAX_HISTORY: usize = 50;

fn legacy_optimize_cloud(_budget: f64) -> f64 { 1500.0 }
fn legacy_compress_cache(ram: f64) -> f64 { ram * 0.25 }
fn legacy_hire_freelance(_team: f64) -> f64 { 2200.0 }
fn legacy_scale_workers(_nodes: f64) -> f64 { 3.0 }

fn real_cpu_work(weight_units: u64) -> f64 {
    let iterations = weight_units * 15_000_000;
    let mut acc: f64 = 1.0;
    for i in 1..=iterations {
        acc += ((i as f64) * 0.0001).sin();
    }
    acc
}

struct Core7RustEngine {
    memory: BTreeMap<String, f64>,
    history: VecDeque<BTreeMap<String, f64>>,
    branches: BTreeMap<String, BTreeMap<String, f64>>,
}

impl Core7RustEngine {
    fn new(init_file: Option<&str>) -> Self {
        let mut memory = BTreeMap::new();
        if let Some(path) = init_file {
            if let Ok(content) = fs::read_to_string(path) {
                for line in content.lines() {
                    let parts: Vec<&str> = line.split_whitespace().collect();
                    if parts.len() == 2 {
                        if let Ok(val) = parts[1].parse::<f64>() {
                            memory.insert(parts[0].to_string(), val);
                        }
                    }
                }
            }
        }
        Self {
            memory,
            history: VecDeque::with_capacity(MAX_HISTORY),
            branches: BTreeMap::new(),
        }
    }

    fn export_json(&self, out_file: &str) {
        let mut out = String::from("{\n");
        let total = self.memory.len();
        for (i, (k, v)) in self.memory.iter().enumerate() {
            let comma = if i + 1 < total { "," } else { "" };
            out.push_str(&format!("  \"{}\": {}{}\n", k, v, comma));
        }
        out.push_str("}\n");
        fs::write(out_file, out).expect("Ошибка записи JSON");
    }

    fn eval_simple(&self, expr: &str) -> f64 {
        let e = expr.trim();
        if e.contains("@ext.compress_cache") { return legacy_compress_cache(*self.memory.get("ram_used").unwrap_or(&0.0)); }
        if e.contains("@ext.scale_workers") { return legacy_scale_workers(*self.memory.get("nodes").unwrap_or(&0.0)); }
        if e.contains("@ext.optimize_cloud") {
            return legacy_optimize_cloud(*self.memory.get("budget").unwrap_or(&0.0));
        }
        if e.contains("@ext.hire_freelance") {
            return legacy_hire_freelance(*self.memory.get("team").unwrap_or(&0.0));
        }
        let tokens: Vec<&str> = e.split_whitespace().collect();
        if tokens.is_empty() { return 0.0; }

        let get_val = |t: &str| -> f64 {
            if let Some(&v) = self.memory.get(t) { v } else { t.parse::<f64>().unwrap_or(0.0) }
        };

        let mut acc = get_val(tokens[0]);
        let mut i = 1;
        while i + 1 < tokens.len() {
            let op = tokens[i];
            let rhs = get_val(tokens[i + 1]);
            match op {
                "+" => acc += rhs,
                "-" => acc -= rhs,
                "*" => acc *= rhs,
                "/" => acc = if rhs != 0.0 { acc / rhs } else { 0.0 },
                _ => {}
            }
            i += 2;
        }
        acc
    }

    fn run(&mut self, script: &str) {
        let mut lines: Vec<String> = Vec::new();
        let mut order: Vec<usize> = Vec::new();

        for raw in script.lines() {
            let l = raw.trim();
            if l.is_empty() { continue; }
            if l.starts_with('#') && l.ends_with(':') && l.contains('-') { continue; }
            if l.starts_with('#') && !l.ends_with(':') {
                for part in l[1..].split(',') {
                    if let Ok(n) = part.trim().parse::<usize>() {
                        if n > 0 { order.push(n - 1); }
                    }
                }
                continue;
            }
            lines.push(l.to_string());
        }

        if !order.is_empty() && order.len() != lines.len() {
            eprintln!("QueueMismatchError: написано {} команд, а в очереди # указано {}!", lines.len(), order.len());
            process::exit(2);
        }
        if order.is_empty() { order = (0..lines.len()).collect(); }

        for idx in order {
            let mut line = lines[idx].clone();

            if line.starts_with('&') {
                if let Some(colon_pos) = line.find(':') {
                    let b_id = line[1..colon_pos].trim().to_string();
                    let rest = line[colon_pos + 1..].trim().to_string();
                    if !self.branches.contains_key(&b_id) {
                        self.branches.insert(b_id.clone(), self.memory.clone());
                    }
                    println!("🌿 [&{}] Rust Ветка #{} -> {}", b_id, b_id, rest);
                    line = rest;
                }
            }

            if (line.starts_with('>') || line.starts_with('<')) && line.contains(':') {
                if let Some(colon_pos) = line.find(':') {
                    let sign = &line[0..1];
                    let val: u64 = line[1..colon_pos].trim().parse().unwrap_or(1);
                    let rest = line[colon_pos + 1..].trim().to_string();
                    let cpu_units = if sign == ">" { val } else { 1 };

                    let t0 = Instant::now();
                    let handle = thread::spawn(move || real_cpu_work(cpu_units));
                    let _ = handle.join();
                    let ms = t0.elapsed().as_secs_f64() * 1000.0;
                    println!("⚙️ [{}{}] Rust ПОТОК CPU ({} ед.) отработал за {:.2} мс", sign, val, cpu_units, ms);
                    line = rest;
                }
            }

            if line.starts_with('~') && line.ends_with('d') {
                if let Ok(steps) = line[1..line.len() - 1].parse::<usize>() {
                    if steps > MAX_HISTORY {
                        eprintln!("HistoryLimitError: откат на {} превышает лимит {}!", steps, MAX_HISTORY);
                        process::exit(3);
                    }
                    let target = self.history.len().saturating_sub(steps);
                    let t0 = Instant::now();
                    if let Some(past) = self.history.get(target).cloned() {
                        self.memory = past;
                        self.history.truncate(target);
                    }
                    let us = t0.elapsed().as_nanos() as f64 / 1000.0;
                    println!(
                        "💥 [~{}d] Rust ГЛУБОКИЙ ОТКАТ за {:.3} мкс! budget={}, team={}, risk={}",
                        steps, us,
                        self.memory.get("budget").unwrap_or(&0.0),
                        self.memory.get("team").unwrap_or(&0.0),
                        self.memory.get("risk").unwrap_or(&0.0)
                    );
                    continue;
                }
            }

            if self.history.len() >= MAX_HISTORY { self.history.pop_front(); }
            self.history.push_back(self.memory.clone());

            if line.starts_with('^') && line.ends_with('m') {
                let b_id = line[1..line.len() - 1].trim().to_string();
                if let Some(base) = self.branches.get(&b_id) {
                    let mut merged = base.clone();
                    for (k, v) in &self.memory { merged.insert(k.clone(), *v); }
                    self.memory = merged;
                    println!("🔀 [^{}m] Rust СЛИЯНИЕ завершено!", b_id);
                }
                continue;
            }

            if line.starts_with("print(") {
                println!(
                    "💬 Rust ВЫВОД: БюджЕ́т [роль:n] сбалансирован: {}, команда: {}, риск: {}",
                    self.memory.get("final_ram").unwrap_or(self.memory.get("final_budget").unwrap_or(&0.0)),
                    self.memory.get("team").unwrap_or(&0.0),
                    self.memory.get("risk").unwrap_or(&0.0)
                );
                continue;
            }

            if let Some(eq_pos) = line.find('=') {
                let var = line[..eq_pos].trim().to_string();
                let expr = line[eq_pos + 1..].trim();
                let val = self.eval_simple(expr);
                self.memory.insert(var.clone(), val);
                println!("📌 Rust Шаг: {} = {}", var, val);
            }
        }
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 { process::exit(1); }
    let script = fs::read_to_string(&args[1]).expect("Ошибка чтения файла");
    let init_file = if args.len() >= 3 { Some(args[2].as_str()) } else { None };
    let mut engine = Core7RustEngine::new(init_file);
    engine.run(&script);
    if args.len() >= 4 { engine.export_json(&args[3]); }
}
