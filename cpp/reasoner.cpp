#include "reasoner.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>
#include <unordered_map>
#include <utility>

namespace nexus {
namespace {

using Bindings = std::unordered_map<std::string, std::string>;

FactKey key_of(const Fact& fact) {
    return {fact.subject, fact.predicate, fact.object};
}

bool valid_text(const std::string& value) {
    if (value.empty()) return false;
    return std::all_of(value.begin(), value.end(), [](unsigned char character) {
        return character >= 32 || character == '\t';
    });
}

void validate_fact(const Fact& fact) {
    if (!valid_text(fact.subject) || !valid_text(fact.predicate) ||
        !valid_text(fact.object) || !valid_text(fact.source)) {
        throw std::invalid_argument("fact fields must be non-empty single-line strings");
    }
    if (!std::isfinite(fact.confidence) || fact.confidence < 0.0 ||
        fact.confidence > 1.0) {
        throw std::invalid_argument("fact confidence must be between 0 and 1");
    }
}

bool unify_value(const std::string& expected, const std::string& actual,
                 Bindings& bindings) {
    if (!expected.empty() && expected.front() == '?') {
        if (expected.size() == 1) throw std::invalid_argument("variable names cannot be empty");
        const auto found = bindings.find(expected);
        if (found != bindings.end()) return found->second == actual;
        bindings.emplace(expected, actual);
        return true;
    }
    return expected == actual;
}

bool unify(const Pattern& pattern, const Fact& fact, Bindings& bindings) {
    Bindings candidate = bindings;
    if (!unify_value(pattern.subject, fact.subject, candidate) ||
        !unify_value(pattern.predicate, fact.predicate, candidate) ||
        !unify_value(pattern.object, fact.object, candidate)) return false;
    bindings = std::move(candidate);
    return true;
}

std::string resolve_value(const std::string& value, const Bindings& bindings) {
    if (!value.empty() && value.front() == '?') {
        const auto found = bindings.find(value);
        if (found == bindings.end()) throw std::invalid_argument("unbound conclusion variable");
        return found->second;
    }
    return value;
}

Fact resolve(const Pattern& pattern, const Bindings& bindings, double confidence,
             const std::string& source) {
    return {resolve_value(pattern.subject, bindings), resolve_value(pattern.predicate, bindings),
            resolve_value(pattern.object, bindings), confidence, source};
}

struct Match {
    Bindings bindings;
    std::vector<Fact> premises;
};

void validate_pattern(const Pattern& pattern) {
    if (!valid_text(pattern.subject) || !valid_text(pattern.predicate) ||
        !valid_text(pattern.object)) {
        throw std::invalid_argument("rule pattern fields must be non-empty strings");
    }
}

void validate_rule(const Rule& rule) {
    if (!valid_text(rule.id) || !valid_text(rule.description) ||
        rule.conditions.empty() || rule.conditions.size() > 16) {
        throw std::invalid_argument("rule id, description and 1..16 conditions are required");
    }
    if (!std::isfinite(rule.weight) || rule.weight < 0.0 || rule.weight > 1.0) {
        throw std::invalid_argument("rule weight must be between 0 and 1");
    }
    std::map<std::string, bool> bound;
    for (const auto& pattern : rule.conditions) {
        validate_pattern(pattern);
        for (const auto* value : {&pattern.subject, &pattern.predicate, &pattern.object}) {
            if (value->front() == '?') {
                if (value->size() == 1) throw std::invalid_argument("empty variable name");
                bound[*value] = true;
            }
        }
    }
    validate_pattern(rule.conclusion);
    for (const auto* value : {&rule.conclusion.subject, &rule.conclusion.predicate,
                              &rule.conclusion.object}) {
        if (value->front() == '?' && !bound[*value]) {
            throw std::invalid_argument("rule conclusion contains an unbound variable");
        }
    }
}

void match_conditions(const std::vector<Pattern>& conditions, std::size_t index,
                      const std::vector<Fact>& facts, const Bindings& bindings,
                      const std::vector<Fact>& premises, std::vector<Match>& output,
                      std::size_t& operations) {
    if (index == conditions.size()) {
        output.push_back({bindings, premises});
        return;
    }
    for (const auto& fact : facts) {
        if (++operations > 100000) {
            throw std::runtime_error("inference safety limit reached (100,000 match operations)");
        }
        Bindings merged = bindings;
        if (unify(conditions[index], fact, merged)) {
            auto next = premises;
            next.push_back(fact);
            match_conditions(conditions, index + 1, facts, merged, next, output, operations);
        }
    }
}

}  // namespace

Reasoner::Reasoner(std::size_t max_rounds) : max_rounds_(max_rounds) {
    if (max_rounds_ == 0 || max_rounds_ > 256) {
        throw std::invalid_argument("max_rounds must be between 1 and 256");
    }
}

std::vector<Fact> Reasoner::infer(const std::vector<Fact>& facts,
                                 const std::vector<Rule>& rules) const {
    if (facts.size() > 10000 || rules.size() > 2000) {
        throw std::invalid_argument("input exceeds the 10,000-fact or 2,000-rule limit");
    }
    std::map<FactKey, Fact> states;
    for (const auto& fact : facts) {
        validate_fact(fact);
        const auto key = key_of(fact);
        const auto found = states.find(key);
        if (found == states.end() || fact.confidence > found->second.confidence) states[key] = fact;
    }
    std::map<std::string, bool> rule_ids;
    for (const auto& rule : rules) {
        validate_rule(rule);
        if (!rule_ids.emplace(rule.id, true).second) {
            throw std::invalid_argument("rule identifiers must be unique");
        }
    }

    std::size_t operations = 0;
    bool converged = false;
    for (std::size_t round = 0; round < max_rounds_; ++round) {
        bool changed = false;
        std::vector<Fact> available;
        available.reserve(states.size());
        for (const auto& entry : states) available.push_back(entry.second);
        for (const auto& rule : rules) {
            std::vector<Match> matches;
            match_conditions(rule.conditions, 0, available, {}, {}, matches, operations);
            for (const auto& match : matches) {
                double weakest = 1.0;
                for (const auto& premise : match.premises) weakest = std::min(weakest, premise.confidence);
                const double score = weakest * rule.weight;
                Fact conclusion = resolve(rule.conclusion, match.bindings, score, "rule:" + rule.id);
                validate_fact(conclusion);
                const auto key = key_of(conclusion);
                const auto current = states.find(key);
                if (current == states.end() || score > current->second.confidence + 1e-12) {
                    states[key] = std::move(conclusion);
                    changed = true;
                }
            }
        }
        if (!changed) {
            converged = true;
            break;
        }
    }
    if (!converged) throw std::runtime_error("reasoning did not reach a fixed point within the configured round limit");

    std::vector<Fact> result;
    for (const auto& entry : states) result.push_back(entry.second);
    return result;
}

std::vector<Fact> Reasoner::query(const std::vector<Fact>& facts, const Pattern& pattern) {
    std::vector<Fact> result;
    for (const auto& fact : facts) {
        Bindings bindings;
        if (unify(pattern, fact, bindings)) result.push_back(fact);
    }
    std::sort(result.begin(), result.end(), [](const Fact& left, const Fact& right) {
        if (left.confidence != right.confidence) return left.confidence > right.confidence;
        return key_of(left) < key_of(right);
    });
    return result;
}

}  // namespace nexus
