            // sorocov: the host is about to clear events for the next
            // top-level call. Save coverage events first, including those
            // from failed calls, which tests never see otherwise.
            if let Ok(path) = std::env::var("SOROCOV_EVENTS") {
                if let Ok(events) = host.get_events() {
                    let mut out = std::string::String::new();
                    for e in events.0.iter() {
                        let body = match &e.event.body {
                            crate::xdr::ContractEventBody::V0(b) => b,
                        };
                        if body.topics.len() != 2 {
                            continue;
                        }
                        let is_cov = match &body.topics[0] {
                            crate::xdr::ScVal::Symbol(s) => s.0.as_slice() == b"sorocov",
                            _ => false,
                        };
                        let id = match &body.topics[1] {
                            crate::xdr::ScVal::U32(id) if is_cov => *id,
                            _ => continue,
                        };
                        let words: std::vec::Vec<std::string::String> = match &body.data {
                            crate::xdr::ScVal::Vec(Some(v)) => v
                                .0
                                .iter()
                                .filter_map(|w| match w {
                                    crate::xdr::ScVal::U32(x) => Some(x.to_string()),
                                    _ => None,
                                })
                                .collect(),
                            _ => continue,
                        };
                        out.push_str(&std::format!(
                            "{{\"module_id\":{},\"words\":[{}],\"failed_call\":{}}}\n",
                            id,
                            words.join(","),
                            e.failed_call
                        ));
                    }
                    if !out.is_empty() {
                        use std::io::Write as _;
                        if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(&path) {
                            let _ = f.write_all(out.as_bytes());
                        }
                    }
                }
            }
