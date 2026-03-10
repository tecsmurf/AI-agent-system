# AI Agent System

A modular AI agent framework that supports tool execution, persistent memory, 
and external API integration.

## Features

- Agent decision loop
- Tool abstraction system
- Wikipedia search integration
- Persistent memory storage
- Interactive CLI interface

## Architecture

User Query
   ↓
Agent
   ↓
Tool Registry
   ↓
Search Tool
   ↓
Wikipedia API

## Tools

- Search Tool (Wikipedia API)

## Memory

Stores query results persistently using JSON.

## Example Commands

search Artificial Intelligence
memory Artificial Intelligence

          User Input
              │
              ▼
           Agent
              │
       ┌──────┴──────┐
       ▼             ▼
   Tool Registry   Memory
       │
       ▼
   Search Tool
       │
       ▼
   Wikipedia API