#![no_std]
//! A small counter with a limit, used to exercise sorocov: it has
//! branches, an error path and a panic path.
use soroban_sdk::{contract, contracterror, contractimpl, contracttype, Address, Env};

#[contracterror]
#[derive(Copy, Clone, Debug, Eq, PartialEq)]
#[repr(u32)]
pub enum Error {
    LimitReached = 1,
    ZeroStep = 2,
}

#[contracttype]
pub enum Key {
    Admin,
    Count,
    Limit,
}

#[contract]
pub struct Counter;

#[contractimpl]
impl Counter {
    pub fn __constructor(env: Env, admin: Address, limit: u32) {
        env.storage().instance().set(&Key::Admin, &admin);
        env.storage().instance().set(&Key::Limit, &limit);
    }

    pub fn increment(env: Env, step: u32) -> Result<u32, Error> {
        if step == 0 {
            return Err(Error::ZeroStep);
        }
        let limit: u32 = env.storage().instance().get(&Key::Limit).unwrap();
        let count: u32 = env.storage().instance().get(&Key::Count).unwrap_or(0);
        let next = count + step;
        if next > limit {
            return Err(Error::LimitReached);
        }
        env.storage().instance().set(&Key::Count, &next);
        Ok(next)
    }

    pub fn reset(env: Env) {
        let admin: Address = env.storage().instance().get(&Key::Admin).unwrap();
        admin.require_auth();
        env.storage().instance().set(&Key::Count, &0u32);
    }

    pub fn set_limit(env: Env, limit: u32) {
        let admin: Address = env.storage().instance().get(&Key::Admin).unwrap();
        admin.require_auth();
        if limit == 0 {
            panic!("limit must be positive");
        }
        env.storage().instance().set(&Key::Limit, &limit);
    }

    pub fn count(env: Env) -> u32 {
        env.storage().instance().get(&Key::Count).unwrap_or(0)
    }
}
