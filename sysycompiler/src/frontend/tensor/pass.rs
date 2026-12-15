//! A pass sees the analysis of its input. After editing, use fresh IDs and
//! request a new analysis before making another analysis-dependent decision.
use super::{analysis::Analysis, Graph};

pub type Pass = fn(&mut Graph, &Analysis) -> Result<(), String>;

/// Analyze (which verifies) before the first pass and after every changed graph.
/// The original remains intact even if a later pass fails.
pub fn run(graph: &mut Graph, passes: &[Pass]) -> Result<Analysis, String> {
    let mut info = graph.analyze()?;
    if passes.is_empty() {
        return Ok(info);
    }
    let mut draft = graph.clone();
    for (index, pass) in passes.iter().enumerate() {
        pass(&mut draft, &info).map_err(|e| format!("tensor pass {index}: {e}"))?;
        info = draft.analyze().map_err(|e| format!("after tensor pass {index}: {e}"))?;
    }
    *graph = draft;
    Ok(info)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::frontend::tensor::{analysis::Fusion, parse};

    #[test]
    fn inspect_shared_and_protected_values_without_rewriting() {
        let mut g = parse("tensor x[2][2]; tensor p[2][2]=x@x; tensor a[2][2]=relu(p);
            tensor b[2][2]=relu(p);").unwrap();
        let original = g.clone();
        let initial = run(&mut g, &[]).unwrap();
        let inspect: Pass = |graph, info| {
            assert_eq!(info.values[1].uses, 2);
            assert_eq!(graph.values[1].user_count(), 2);
            assert_eq!(info.values[1].fusion, Fusion::MultipleUses);
            assert_eq!(info.values[graph.output].fusion, Fusion::Output);
            Ok(())
        };
        assert_eq!(run(&mut g, &[inspect]).unwrap(), initial);
        assert_eq!(g, original);
    }

    #[test]
    fn refresh_between_passes_and_discard_invalid_pipeline() {
        let mut g = parse("tensor x[2]; tensor y[2]=relu(x);").unwrap();
        let original = g.clone();
        let redirect: Pass = |graph, _| graph.set_output(0);
        let check: Pass = |graph, info| {
            assert!(!info.values[1].reachable);
            assert_eq!(*info, graph.analyze()?);
            Ok(())
        };
        let corrupt: Pass = |graph, _| {
            graph.values[0].users.clear();
            Ok(())
        };
        assert!(run(&mut g, &[redirect, check, corrupt]).is_err());
        assert_eq!(g, original);
        let result = run(&mut g, &[redirect, check]).unwrap();
        assert_eq!(result, g.analyze().unwrap());
        assert_eq!(g.output, 0);
    }
}
