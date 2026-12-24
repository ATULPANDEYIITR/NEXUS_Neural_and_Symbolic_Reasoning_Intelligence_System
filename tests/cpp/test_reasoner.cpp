#include "reasoner.hpp"

#include <cmath>
#include <iostream>
#include <stdexcept>
#include <vector>

namespace {
void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

void test_forward_chaining_and_confidence() {
    const std::vector<nexus::Fact> facts{
        {"alice", "has_skill", "python", 0.9, "test"},
        {"alice", "completed", "project", 0.8, "test"},
    };
    const std::vector<nexus::Rule> rules{
        {"R1", "derive capability", {{"?person", "has_skill", "python"}},
         {"?person", "capable_of", "coding"}, 0.95},
        {"R2", "derive experience", {{"?person", "capable_of", "coding"},
         {"?person", "completed", "project"}},
         {"?person", "has_experience", "delivery"}, 0.9},
    };
    const auto result = nexus::Reasoner{}.infer(facts, rules);
    const auto matches = nexus::Reasoner::query(result, {"alice", "has_experience", "delivery"});
    require(matches.size() == 1, "expected one chained conclusion");
    require(std::abs(matches.front().confidence - 0.72) < 1e-9, "incorrect confidence aggregation");
}

void test_invalid_confidence_is_rejected() {
    bool thrown = false;
    try { (void)nexus::Reasoner{}.infer({{"alice", "knows", "bob", 1.2, "test"}}, {}); }
    catch (const std::invalid_argument&) { thrown = true; }
    require(thrown, "invalid confidence should be rejected");
}

void test_round_limit_does_not_return_partial_closure() {
    const std::vector<nexus::Fact> facts{{"alice", "has_skill", "python", 0.9, "test"}};
    const std::vector<nexus::Rule> rules{
        {"R1", "derive", {{"?person", "has_skill", "python"}},
         {"?person", "capable_of", "coding"}, 1.0},
        {"R2", "chain", {{"?person", "capable_of", "coding"}},
         {"?person", "has_experience", "delivery"}, 1.0},
    };
    bool thrown = false;
    try { (void)nexus::Reasoner(1).infer(facts, rules); }
    catch (const std::runtime_error&) { thrown = true; }
    require(thrown, "round limit must not silently return a partial closure");
}

void test_unbound_conclusion_variable_is_rejected() {
    bool thrown = false;
    try {
        const std::vector<nexus::Rule> rules{
            {"R1", "invalid", {{"?person", "has_skill", "python"}},
             {"?other", "capable_of", "coding"}, 1.0},
        };
        (void)nexus::Reasoner{}.infer({}, rules);
    } catch (const std::invalid_argument&) { thrown = true; }
    require(thrown, "unbound conclusion variables should be rejected");
}
}  // namespace

int main() {
    try {
        test_forward_chaining_and_confidence();
        test_invalid_confidence_is_rejected();
        test_round_limit_does_not_return_partial_closure();
        test_unbound_conclusion_variable_is_rejected();
        std::cout << "All C++ tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "C++ test failure: " << error.what() << '\n';
        return 1;
    }
}
