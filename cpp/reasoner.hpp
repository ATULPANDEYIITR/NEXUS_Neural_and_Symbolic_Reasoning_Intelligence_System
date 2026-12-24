#pragma once

#include <cstddef>
#include <map>
#include <string>
#include <tuple>
#include <vector>

namespace nexus {

struct Fact {
    std::string subject;
    std::string predicate;
    std::string object;
    double confidence{1.0};
    std::string source{"input"};
};

struct Pattern {
    std::string subject;
    std::string predicate;
    std::string object;
};

struct Rule {
    std::string id;
    std::string description;
    std::vector<Pattern> conditions;
    Pattern conclusion;
    double weight{1.0};
};

using FactKey = std::tuple<std::string, std::string, std::string>;

class Reasoner {
public:
    explicit Reasoner(std::size_t max_rounds = 64);
    std::vector<Fact> infer(const std::vector<Fact>& facts,
                            const std::vector<Rule>& rules) const;
    static std::vector<Fact> query(const std::vector<Fact>& facts,
                                   const Pattern& pattern);

private:
    std::size_t max_rounds_;
};

}  // namespace nexus
