
#include <iostream>
#include <fstream>
#include <sstream>
#include <vector>
#include <deque>
#include <string>
#include <map>
#include <regex>
#include <cmath>
#include <chrono>
#include <thread>

using namespace std;

// Внешние C++ функции (Legacy Bridge @ext)
double legacy_optimize_cloud(double budget) {
    return 1500.0; // Экономия 1500 на серверах
}
double legacy_hire_freelance(double team) {
    return 2200.0; // Затраты 2200 на аутсорс
}

// Реальная нагрузка на ядро процессора (пропорционально весу >N или <N)
void real_cpu_work(int weight_units, double& sink) {
    long iterations = weight_units * 15000000L; // 15 млн циклов на единицу веса
    double acc = 1.0;
    for (long i = 1; i <= iterations; ++i) {
        acc += std::sin(i * 0.0001);
    }
    sink = acc;
}

class Core7RealCpp {
public:
    map<string, double> memory;
    const size_t MAX_HISTORY = 50;
    deque<map<string, double>> history;
    map<string, map<string, double>> branches;

    Core7RealCpp(const string& init_file = "") {
        if (!init_file.empty()) {
            ifstream inf(init_file);
            string k; double v;
            while (inf >> k >> v) memory[k] = v;
        }
    }
    void export_json(const string& out_file) {
        ofstream outf(out_file);
        outf << "{\n";
        size_t i = 0;
        for (const auto& kv : memory) {
            outf << "  \"" << kv.first << "\": " << kv.second << (++i < memory.size() ? "," : "") << "\n";
        }
        outf << "}\n";
    }

    string trim(const string& s) {
        size_t a = s.find_first_not_of(" \t\r\n");
        if (a == string::npos) return "";
        size_t b = s.find_last_not_of(" \t\r\n");
        return s.substr(a, b - a + 1);
    }

    double eval_simple(string expr) {
        expr = trim(expr);
        if (expr.find("@ext.optimize_cloud") != string::npos) {
            return legacy_optimize_cloud(memory["budget"]);
        }
        if (expr.find("@ext.hire_freelance") != string::npos) {
            return legacy_hire_freelance(memory["team"]);
        }
        stringstream ss(expr);
        string tok;
        vector<string> tokens;
        while (ss >> tok) tokens.push_back(tok);

        auto get_val = [&](const string& t) -> double {
            if (memory.count(t)) return memory[t];
            try { return stod(t); } catch (...) { return 0.0; }
        };

        if (tokens.empty()) return 0.0;
        double acc = get_val(tokens[0]);
        for (size_t i = 1; i + 1 < tokens.size(); i += 2) {
            string op = tokens[i];
            double rhs = get_val(tokens[i + 1]);
            if (op == "+") acc += rhs;
            else if (op == "-") acc -= rhs;
            else if (op == "*") acc *= rhs;
            else if (op == "/") acc = (rhs != 0.0) ? acc / rhs : 0.0;
        }
        return acc;
    }

    void run(const string& script) {
        stringstream ss(script);
        string raw;
        vector<string> lines;
        vector<int> order;
        while (getline(ss, raw)) {
            string l = trim(raw);
            if (l.empty()) continue;
            if (regex_match(l, regex("^#\\d+-\\d+:$"))) continue;
            if (regex_match(l, regex("^#\\d+(,\\d+)*$"))) {
                string nums = l.substr(1);
                stringstream ns(nums);
                string item;
                while (getline(ns, item, ',')) order.push_back(stoi(item) - 1);
                continue;
            }
            lines.push_back(l);
        }

        if (!order.empty() && order.size() != lines.size()) {
            cerr << "QueueMismatchError: написано " << lines.size()
                 << " команд, а в очереди # указано " << order.size() << "!" << endl;
            exit(2);
        }
        if (order.empty()) {
            for (int i = 0; i < (int)lines.size(); ++i) order.push_back(i);
        }

        for (int idx : order) {
            string line = lines[idx];
            smatch m;

            // 1. Снятие префикса ветки &N:
            if (regex_match(line, m, regex("^&(\\d+):\\s*(.*)$"))) {
                string b_id = m[1];
                if (!branches.count(b_id)) branches[b_id] = memory;
                cout << "🌿 [&" << b_id << "] Ветка #" << b_id << " -> " << m[2] << endl;
                line = trim(m[2]);
            }

            // 2. РЕАЛЬНОЕ АППАРАТНОЕ ИСПОЛНЕНИЕ ВЕСОВ (>N или <N) ЧЕРЕЗ ПОТОКИ CPU
            if (regex_match(line, m, regex("^([><])(\\d+):\\s*(.*)$"))) {
                string sign = m[1];
                int val = stoi(m[2]);
                line = trim(m[3]);
                int cpu_units = (sign == ">") ? val : 1;

                auto t0 = chrono::high_resolution_clock::now();
                double dummy_out = 0.0;
                // Запускаем реальный системный поток процессора под эту задачу
                std::thread worker(real_cpu_work, cpu_units, std::ref(dummy_out));
                worker.join();
                auto t1 = chrono::high_resolution_clock::now();
                double ms = chrono::duration<double, milli>(t1 - t0).count();

                cout << "⚙️ [" << sign << val << "] РЕАЛЬНЫЙ ПОТОК CPU (" << cpu_units
                     << " ед. мощности) отработал за " << ms << " мс" << endl;
            }

            // 3. Глубокий откат времени ~Nd с защитой от переполнения
            if (regex_match(line, m, regex("^~(\\d+)d$"))) {
                int steps = stoi(m[1]);
                if (steps > (int)MAX_HISTORY) {
                    cerr << "HistoryLimitError: запрошен откат на " << steps
                         << " шагов, но максимальный лимит буфера = " << MAX_HISTORY << "!" << endl;
                    exit(3);
                }
                int target = std::max(0, (int)history.size() - steps);
                auto t0 = chrono::high_resolution_clock::now();
                memory = history[target];
                history.resize(target);
                auto t1 = chrono::high_resolution_clock::now();
                double us = chrono::duration<double, micro>(t1 - t0).count();
                cout << "💥 [~" << steps << "d] ГЛУБОКИЙ ОТКАТ на " << steps << " шага за " << us
                     << " мкс! Восстановлено: budget=" << memory["budget"]
                     << ", team=" << memory["team"] << ", risk=" << memory["risk"] << endl;
                continue;
            }

            if (history.size() >= MAX_HISTORY) history.pop_front();
            history.push_back(memory);

            // 4. Слияние веток ^Nm
            if (regex_match(line, m, regex("^\\^(\\d+)m$"))) {
                string b_id = m[1];
                if (branches.count(b_id)) {
                    map<string, double> merged = branches[b_id];
                    for (auto& kv : memory) merged[kv.first] = kv.second;
                    memory = merged;
                    cout << "🔀 [^" << b_id << "m] СЛИЯНИЕ веток завершено!" << endl;
                }
                continue;
            }

            // 5. Вывод print(...)
            if (line.rfind("print(", 0) == 0) {
                cout << "💬 ВЫВОД: БюджЕ́т [роль:n] сбалансирован: " << memory["final_budget"]
                     << ", команда: " << memory["team"] << ", риск: " << memory["risk"] << endl;
                continue;
            }

            // 6. Присваивание var = expr
            size_t eq = line.find('=');
            if (eq != string::npos) {
                string var = trim(line.substr(0, eq));
                string expr = trim(line.substr(eq + 1));
                memory[var] = eval_simple(expr);
                cout << "📌 Шаг: " << var << " = " << memory[var] << endl;
            }
        }
    }
};

int main(int argc, char* argv[]) {
    if (argc < 2) return 1;
    ifstream f(argv[1]);
    stringstream buf;
    buf << f.rdbuf();
    Core7RealCpp engine(argc >= 3 ? argv[2] : "");
    engine.run(buf.str());
    if (argc >= 4) engine.export_json(argv[3]);
    return 0;
}
