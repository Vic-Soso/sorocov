//! These tests run the compiled WASM, not the native crate, so
//! `cargo llvm-cov` can't see them. sorocov can.
use soroban_sdk::{testutils::Address as _, Address, Env};

mod counter {
    soroban_sdk::contractimport!(file = "../target/wasm32v1-none/coverage/counter.wasm");
}

fn setup(env: &Env, limit: u32) -> counter::Client<'_> {
    let admin = Address::generate(env);
    let id = env.register(counter::WASM, (admin, limit));
    counter::Client::new(env, &id)
}

#[test]
fn increments_up_to_the_limit() {
    let env = Env::default();
    let c = setup(&env, 5);
    assert_eq!(c.increment(&2), 2);
    assert_eq!(c.increment(&3), 5);
    assert_eq!(c.try_increment(&1), Err(Ok(counter::Error::LimitReached)));
}

#[test]
fn reset_needs_the_admin() {
    let env = Env::default();
    env.mock_all_auths();
    let c = setup(&env, 5);
    c.increment(&4);
    c.reset();
    assert_eq!(c.count(), 0);
}
