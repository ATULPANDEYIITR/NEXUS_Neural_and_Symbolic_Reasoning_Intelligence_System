#include "reasoner.hpp"

#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

namespace {
void print_help() {
    std::cout << "NEXUS C++17 reference reasoner 1.0.0\n"
              << "Usage: nexus_cpp [--help] [--version]\n";
}

int run_demo() {
    using namespace nexus;
    const std::vector<Fact> facts{
        {"researcher_01", "has_skill", "python", 0.96, "synthetic_profile"},
        {"researcher_01", "has_skill", "knowledge_graphs", 0.91, "synthetic_profile"},
        {"researcher_01", "completed_project", "reasoning_prototype", 0.94, "synthetic_record"},
    };
    const std::vector<Rule> rules{
        {"R-001", "Skills support symbolic reasoning capability.",
         {{"?person", "has_skill", "python"}, {"?person", "has_skill", "knowledge_graphs"}},
         {"?person", "capable_of", "symbolic_reasoning"}, 0.98},
        {"R-002", "Capability and project history support experience.",
         {{"?person", "capable_of", "symbolic_reasoning"}, {"?person", "completed_project", "reasoning_prototype"}},
         {"?person", "has_experience", "hybrid_reasoning_systems"}, 0.95},
    };
    const auto result = Reasoner{}.infer(facts, rules);
    std::cout << "NEXUS // C++17 symbolic reasoning demo\nFacts in closure: " << result.size() << "\n\n";
    for (const auto& fact : result) {
        std::cout << std::left << std::setw(7)
                  << (fact.source.rfind("rule:", 0) == 0 ? "DERIVED" : "INPUT")
                  << " " << fact.subject << " --" << fact.predicate << "--> " << fact.object
                  << "  [score=" << std::fixed << std::setprecision(3) << fact.confidence << "]\n";
    }
    std::cout << "\nScores are evidence rankings, not calibrated probabilities.\n";
    return 0;
}
}  // namespace

int main(int argc, char* argv[]) {
    if (argc > 1) {
        const std::string command(argv[1]);
        if (command == "--help" || command == "-h") { print_help(); return 0; }
        if (command == "--version") { std::cout << "NEXUS C++17 1.0.0\n"; return 0; }
        std::cerr << "Unknown option: " << command << " (use --help)\n";
        return 2;
    }
    try { return run_demo(); }
    catch (const std::exception& error) {
        std::cerr << "nexus_cpp: error: " << error.what() << '\n';
        return 2;
    }
}
