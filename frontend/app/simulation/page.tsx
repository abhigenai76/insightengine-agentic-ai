'use client';

import React, { useEffect, useState } from 'react';
import { AppShell } from '@/components/AppShell';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { PageHeader } from '@/components/ui/PageHeader';
import { api } from '@/lib/api';
import {
  DecisionSummary,
  SimulationCreateInput,
  SimulationDetail,
  SimulationSummary,
} from '@/lib/types';
import {
  Sliders,
  Play,
  Lock,
  RotateCcw,
  Scale,
  Activity,
  Plus,
  Trash2,
  AlertTriangle,
  CheckCircle2,
  FileText,
  TrendingUp,
  Layers,
} from 'lucide-react';

export default function SimulationPage() {
  const [decisions, setDecisions] = useState<DecisionSummary[]>([]);
  const [selectedDecisionId, setSelectedDecisionId] = useState<string>('');
  const [loadingDecisions, setLoadingDecisions] = useState<boolean>(true);

  // Scenario configuration state
  const [scenarioName, setScenarioName] = useState<string>('Scenario A: +5% Revenue, +2% Opex');
  const [description, setDescription] = useState<string>('Hypothetical price elasticity and wage inflation evaluation.');
  const [drivers, setDrivers] = useState<SimulationCreateInput[]>([
    {
      variable_name: 'revenue_change_pct',
      assumed_value: 5.0,
      unit: '%',
      source_type: 'SIMULATION_ASSUMPTION',
      rationale: 'Hypothetical 5% revenue increase',
    },
    {
      variable_name: 'operating_expense_change_pct',
      assumed_value: 2.0,
      unit: '%',
      source_type: 'SIMULATION_ASSUMPTION',
      rationale: 'Hypothetical 2% operating cost inflation',
    },
  ]);

  // Execution & results state
  const [running, setRunning] = useState<boolean>(false);
  const [activeSimulation, setActiveSimulation] = useState<SimulationDetail | null>(null);
  const [savedSimulations, setSavedSimulations] = useState<SimulationSummary[]>([]);
  const [validationError, setValidationError] = useState<string | null>(null);

  // 1. Fetch available user decisions on mount
  useEffect(() => {
    async function loadDecisions() {
      try {
        setLoadingDecisions(true);
        const decList = await api.getDecisions();
        setDecisions(decList);
        if (decList.length > 0) {
          setSelectedDecisionId(decList[0].id);
        }
      } catch (err) {
        console.error('Failed to load decisions:', err);
      } finally {
        setLoadingDecisions(false);
      }
    }
    loadDecisions();
  }, []);

  // 2. Fetch saved simulations when selected decision changes
  useEffect(() => {
    async function loadSimulationsForDecision() {
      if (!selectedDecisionId) {
        setSavedSimulations([]);
        return;
      }
      try {
        const sims = await api.getSimulations(selectedDecisionId);
        setSavedSimulations(sims);
      } catch (err) {
        console.error('Failed to load simulations for decision:', err);
      }
    }
    loadSimulationsForDecision();
  }, [selectedDecisionId]);

  // Handler to add a new driver variable
  const handleAddDriver = () => {
    setDrivers((prev) => [
      ...prev,
      {
        variable_name: 'price_change_pct',
        assumed_value: 0.0,
        unit: '%',
        source_type: 'SIMULATION_ASSUMPTION',
        rationale: 'Hypothetical driver assumption',
      },
    ]);
  };

  // Handler to remove a driver variable
  const handleRemoveDriver = (index: number) => {
    setDrivers((prev) => prev.filter((_, i) => i !== index));
  };

  // Handler to update a driver variable
  const handleUpdateDriver = (index: number, field: keyof SimulationCreateInput, value: string | number) => {
    setDrivers((prev) => {
      const updated = [...prev];
      updated[index] = {
        ...updated[index],
        [field]: value,
      };
      return updated;
    });
  };

  // Preset configurations
  const applyPreset = (type: string) => {
    if (type === 'rev_opex') {
      setScenarioName('Scenario A: +5% Revenue, +2% Opex');
      setDrivers([
        { variable_name: 'revenue_change_pct', assumed_value: 5.0, unit: '%', source_type: 'SIMULATION_ASSUMPTION', rationale: '+5% revenue growth' },
        { variable_name: 'operating_expense_change_pct', assumed_value: 2.0, unit: '%', source_type: 'SIMULATION_ASSUMPTION', rationale: '+2% operating expense inflation' },
      ]);
    } else if (type === 'elasticity') {
      setScenarioName('Scenario B: Price Elasticity (-2% Price, +3% Volume)');
      setDrivers([
        { variable_name: 'price_change_pct', assumed_value: -2.0, unit: '%', source_type: 'SIMULATION_ASSUMPTION', rationale: 'Price discount shock' },
        { variable_name: 'volume_change_pct', assumed_value: 3.0, unit: '%', source_type: 'SIMULATION_ASSUMPTION', rationale: 'Volume lift' },
        { variable_name: 'operating_expense_change_pct', assumed_value: 1.0, unit: '%', source_type: 'SIMULATION_ASSUMPTION', rationale: 'Fulfillment cost shift' },
      ]);
    } else if (type === 'expansion') {
      setScenarioName('Scenario C: Omnichannel Expansion');
      setDrivers([
        { variable_name: 'revenue_change_pct', assumed_value: 6.5, unit: '%', source_type: 'SIMULATION_ASSUMPTION', rationale: 'E-commerce and pickup expansion' },
        { variable_name: 'operating_expense_change_pct', assumed_value: 3.5, unit: '%', source_type: 'SIMULATION_ASSUMPTION', rationale: 'Supply chain automation run-rate' },
        { variable_name: 'investment_spending_billion', assumed_value: 1.5, unit: 'USD Billion', source_type: 'SIMULATION_ASSUMPTION', rationale: 'Direct technology capex/opex' },
      ]);
    }
  };

  // Execute Simulation
  const handleExecuteSimulation = async () => {
    if (!selectedDecisionId) {
      setValidationError('Please select or create a decision first.');
      return;
    }
    if (drivers.length === 0) {
      setValidationError('Please define at least one hypothetical driver variable.');
      return;
    }

    try {
      setRunning(true);
      setValidationError(null);

      // 1. Create Simulation
      const created = await api.createSimulation({
        decision_id: selectedDecisionId,
        name: scenarioName.trim() || 'Custom Scenario',
        description: description.trim() || undefined,
        base_currency: 'USD',
        inputs: drivers,
      });

      // 2. Run deterministic calculation engine
      const runResult = await api.runSimulation(created.id);
      setActiveSimulation(runResult);

      // 3. Refresh saved scenarios list
      const sims = await api.getSimulations(selectedDecisionId);
      setSavedSimulations(sims);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setValidationError(msg);
    } finally {
      setRunning(false);
    }
  };

  // Load a previously saved simulation
  const handleSelectSaved = async (id: string) => {
    try {
      setRunning(true);
      setValidationError(null);
      const sim = await api.getSimulation(id);
      setActiveSimulation(sim);
      setScenarioName(sim.name);
      setDescription(sim.description || '');
      setDrivers(
        sim.inputs.map((inp) => ({
          variable_name: inp.variable_name,
          assumed_value: inp.assumed_value,
          unit: inp.unit,
          source_type: inp.source_type,
          rationale: inp.rationale,
        }))
      );
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setValidationError(msg);
    } finally {
      setRunning(false);
    }
  };

  // Delete a simulation
  const handleDeleteSaved = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await api.deleteSimulation(id);
      if (activeSimulation?.id === id) {
        setActiveSimulation(null);
      }
      setSavedSimulations((prev) => prev.filter((s) => s.id !== id));
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setValidationError(msg);
    }
  };

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-6 max-w-7xl mx-auto pb-12">
          <PageHeader
            title="Strategic Simulation Sandbox"
            subtitle="Isolated deterministic what-if scenario evaluation for retail pricing shocks, cost inflation, and demand elasticity"
            actions={
              <div className="flex items-center gap-2">
                <span className="px-2.5 py-1 rounded-sm bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 text-[11px] font-mono">
                  DETERMINISTIC PYTHON ENGINE
                </span>
                <span className="px-2.5 py-1 rounded-sm bg-amber-500/10 text-amber-300 border border-amber-500/20 text-[11px] font-mono">
                  SANDBOX ISOLATED
                </span>
              </div>
            }
          />

          {/* Validation Error Banner */}
          {validationError && (
            <div className="p-4 rounded-sm border border-rose-500/30 bg-rose-500/10 text-rose-300 text-xs flex items-start gap-3">
              <AlertTriangle size={16} className="mt-0.5 shrink-0 text-rose-400" />
              <div className="space-y-1">
                <span className="font-semibold block">Scenario Validation Error</span>
                <p className="text-slate-300 font-mono text-[11px]">{validationError}</p>
              </div>
            </div>
          )}

          {/* 3-Column Scenario Workspace */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* ── LEFT PANE: Scenario Configuration (4 Cols) ─────────────── */}
            <div className="lg:col-span-4 bg-[#0A111A] border border-white/[0.08] rounded-sm p-5 space-y-5">
              <div className="flex items-center justify-between pb-3 border-b border-white/[0.06]">
                <div className="flex items-center gap-2">
                  <Sliders size={15} className="text-cyan-400" />
                  <h3 className="text-xs font-semibold text-white">Scenario Drivers</h3>
                </div>
                <button
                  type="button"
                  onClick={() => applyPreset('rev_opex')}
                  className="text-[10px] text-slate-400 hover:text-slate-200 flex items-center gap-1 font-mono"
                >
                  <RotateCcw size={10} />
                  <span>Reset Default</span>
                </button>
              </div>

              {/* Decision Selector */}
              <div className="space-y-1.5 text-xs">
                <label className="text-slate-300 font-medium">Associated Strategic Decision</label>
                {loadingDecisions ? (
                  <div className="text-[11px] text-slate-500">Loading decisions...</div>
                ) : decisions.length === 0 ? (
                  <div className="p-2.5 rounded-sm bg-[#0E1722] border border-white/[0.06] text-[11px] text-slate-400">
                    No decisions found. Please create a decision first.
                  </div>
                ) : (
                  <select
                    value={selectedDecisionId}
                    onChange={(e) => setSelectedDecisionId(e.target.value)}
                    className="w-full px-3 py-2 rounded-sm border border-white/[0.1] bg-[#071019] text-slate-200 text-xs focus:outline-none focus:border-cyan-500"
                  >
                    {decisions.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.title} ({d.status})
                      </option>
                    ))}
                  </select>
                )}
              </div>

              {/* Scenario Presets */}
              <div className="space-y-1.5 text-xs">
                <label className="text-slate-300 font-medium">Scenario Presets</label>
                <div className="grid grid-cols-3 gap-1.5">
                  <button
                    type="button"
                    onClick={() => applyPreset('rev_opex')}
                    className="py-1.5 px-2 rounded-sm bg-[#0E1722] hover:bg-cyan-500/10 hover:border-cyan-500/40 border border-white/[0.06] text-[10px] font-mono text-slate-300 transition-colors text-center"
                  >
                    +5% Rev / +2% Cost
                  </button>
                  <button
                    type="button"
                    onClick={() => applyPreset('elasticity')}
                    className="py-1.5 px-2 rounded-sm bg-[#0E1722] hover:bg-cyan-500/10 hover:border-cyan-500/40 border border-white/[0.06] text-[10px] font-mono text-slate-300 transition-colors text-center"
                  >
                    Price Elasticity
                  </button>
                  <button
                    type="button"
                    onClick={() => applyPreset('expansion')}
                    className="py-1.5 px-2 rounded-sm bg-[#0E1722] hover:bg-cyan-500/10 hover:border-cyan-500/40 border border-white/[0.06] text-[10px] font-mono text-slate-300 transition-colors text-center"
                  >
                    Expansion $1.5B
                  </button>
                </div>
              </div>

              {/* Scenario Name */}
              <div className="space-y-1.5 text-xs">
                <label className="text-slate-300 font-medium">Scenario Name</label>
                <input
                  type="text"
                  value={scenarioName}
                  onChange={(e) => setScenarioName(e.target.value)}
                  className="w-full px-3 py-2 rounded-sm border border-white/[0.1] bg-[#071019] text-slate-200 text-xs focus:outline-none focus:border-cyan-500"
                  placeholder="e.g. Scenario A: Baseline Shock"
                />
              </div>

              {/* Dynamic Drivers List */}
              <div className="space-y-3 pt-1">
                <div className="flex items-center justify-between">
                  <span className="text-slate-300 font-medium text-xs">Hypothetical Assumption Variables</span>
                  <button
                    type="button"
                    onClick={handleAddDriver}
                    className="text-[10px] text-cyan-400 hover:text-cyan-300 flex items-center gap-1 font-mono"
                  >
                    <Plus size={12} />
                    <span>Add Variable</span>
                  </button>
                </div>

                <div className="space-y-2.5">
                  {drivers.map((driver, idx) => (
                    <div
                      key={idx}
                      className="p-3 rounded-sm bg-[#071019] border border-white/[0.06] space-y-2 relative"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-[10px] font-mono text-cyan-400 font-bold uppercase">
                          Variable {idx + 1}
                        </span>
                        {drivers.length > 1 && (
                          <button
                            type="button"
                            onClick={() => handleRemoveDriver(idx)}
                            className="text-slate-500 hover:text-rose-400"
                          >
                            <Trash2 size={12} />
                          </button>
                        )}
                      </div>

                      <div className="grid grid-cols-2 gap-2">
                        <div>
                          <label className="text-[10px] text-slate-400 block mb-1">Variable Name</label>
                          <select
                            value={driver.variable_name}
                            onChange={(e) => handleUpdateDriver(idx, 'variable_name', e.target.value)}
                            className="w-full px-2 py-1.5 rounded-sm border border-white/[0.08] bg-[#0A111A] text-slate-200 text-[11px]"
                          >
                            <option value="revenue_change_pct">revenue_change_pct</option>
                            <option value="operating_expense_change_pct">operating_expense_change_pct</option>
                            <option value="price_change_pct">price_change_pct</option>
                            <option value="volume_change_pct">volume_change_pct</option>
                            <option value="investment_spending_billion">investment_spending_billion</option>
                            <option value="assumed_revenue_billion">assumed_revenue_billion</option>
                            <option value="assumed_operating_expense_billion">assumed_operating_expense_billion</option>
                          </select>
                        </div>

                        <div>
                          <label className="text-[10px] text-slate-400 block mb-1">Assumed Value</label>
                          <input
                            type="number"
                            step="0.1"
                            value={driver.assumed_value}
                            onChange={(e) => handleUpdateDriver(idx, 'assumed_value', parseFloat(e.target.value) || 0)}
                            className="w-full px-2 py-1.5 rounded-sm border border-white/[0.08] bg-[#0A111A] text-cyan-300 font-mono text-[11px]"
                          />
                        </div>
                      </div>

                      <div className="flex items-center justify-between text-[10px] font-mono text-slate-500 pt-0.5">
                        <span>Tag: {driver.source_type || 'SIMULATION_ASSUMPTION'}</span>
                        <span>Unit: {driver.unit}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Execution Button */}
              <div className="pt-2">
                <button
                  type="button"
                  onClick={handleExecuteSimulation}
                  disabled={running || !selectedDecisionId}
                  className="w-full py-2.5 px-4 rounded-sm bg-cyan-600 hover:bg-cyan-500 disabled:bg-[#0E1722] disabled:text-slate-500 text-white text-xs font-semibold transition-colors flex items-center justify-center gap-2 shadow-lg shadow-cyan-950/20"
                >
                  <Play size={13} className={running ? 'animate-spin' : ''} />
                  <span>{running ? 'Calculating Scenario...' : 'Execute Deterministic Simulation'}</span>
                </button>
                <span className="text-[10px] text-slate-400 text-center block mt-1.5 font-mono">
                  Python calculations execute in isolated sandbox
                </span>
              </div>
            </div>

            {/* ── CENTER PANE: Comparison & Sensitivity Output Area (5 Cols) ─── */}
            <div className="lg:col-span-5 bg-[#0A111A] border border-white/[0.08] rounded-sm p-5 space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-white/[0.06]">
                <div className="flex items-center gap-2">
                  <Scale size={15} className="text-cyan-400" />
                  <h3 className="text-xs font-semibold text-white">Scenario Comparison Area</h3>
                </div>
                {activeSimulation && (
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded-sm bg-cyan-500/10 text-cyan-300 border border-cyan-500/20">
                    STATUS: {activeSimulation.status}
                  </span>
                )}
              </div>

              {/* Prominent Hypothetical Notice */}
              <div className="p-3 rounded-sm border border-amber-500/30 bg-amber-500/5 space-y-1">
                <div className="flex items-center gap-2 text-[10px] font-mono uppercase font-bold text-amber-300">
                  <AlertTriangle size={12} />
                  <span>SIMULATION · HYPOTHETICAL · USER-DEFINED ASSUMPTION</span>
                </div>
                <p className="text-[11px] text-slate-400 leading-relaxed">
                  These calculated figures represent synthetic &quot;what-if&quot; evaluations. Never present hypothetical values as actual Walmart operational data or guidance.
                </p>
              </div>

              {/* Side-by-side Baseline vs Simulation Header */}
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="p-3 rounded-sm border border-emerald-500/20 bg-emerald-500/5 space-y-1">
                  <span className="text-[10px] font-mono uppercase font-bold text-emerald-400 block">
                    OBSERVED BASELINE
                  </span>
                  <div className="font-semibold text-white">
                    {activeSimulation?.baseline_revenue ? `$${activeSimulation.baseline_revenue}B Rev` : 'Walmart FY24 10-K'}
                  </div>
                  <div className="text-[10px] font-mono text-emerald-400">REAL_PUBLIC_DATA</div>
                </div>

                <div className="p-3 rounded-sm border border-amber-500/20 bg-amber-500/5 space-y-1">
                  <span className="text-[10px] font-mono uppercase font-bold text-amber-400 block">
                    SIMULATED VARIANT
                  </span>
                  <div className="font-semibold text-white">
                    {activeSimulation ? activeSimulation.name : 'What-If Delta'}
                  </div>
                  <div className="text-[10px] font-mono text-amber-400">SIMULATION_ASSUMPTION + DERIVED</div>
                </div>
              </div>

              {/* Dynamic Results Display */}
              {!activeSimulation ? (
                <div className="p-8 text-center border border-dashed border-white/[0.08] rounded-sm bg-[#071019] space-y-2">
                  <Activity size={20} className="mx-auto text-slate-500 mb-1" />
                  <div className="text-xs font-semibold text-white">
                    Simulation Ready To Execute
                  </div>
                  <p className="text-[11px] text-slate-400 max-w-sm mx-auto leading-relaxed">
                    Configure your hypothetical assumption drivers on the left and click &quot;Execute Deterministic Simulation&quot; to compute exact mathematical impacts against audited FY24 disclosures.
                  </p>
                </div>
              ) : (
                <div className="space-y-3 pt-1">
                  <div className="flex items-center justify-between text-[11px] text-slate-400 font-mono">
                    <span>Metric Comparison</span>
                    <span>Auditable Results</span>
                  </div>

                  <div className="space-y-2">
                    {activeSimulation.results.map((res) => {
                      const isPositive = res.delta_value > 0;
                      const deltaColor = isPositive ? 'text-emerald-400' : res.delta_value < 0 ? 'text-rose-400' : 'text-slate-400';

                      return (
                        <div
                          key={res.id}
                          className="p-3 rounded-sm bg-[#071019] border border-white/[0.06] space-y-2"
                        >
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-semibold text-white">
                              {res.metric_name}
                            </span>
                            <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-sm bg-cyan-500/10 text-cyan-300 border border-cyan-500/20">
                              {res.provenance}
                            </span>
                          </div>

                          <div className="grid grid-cols-3 gap-2 text-xs pt-1 border-t border-white/[0.04]">
                            <div>
                              <span className="text-[10px] font-mono text-slate-400 block">Baseline</span>
                              <span className="font-mono text-slate-200">
                                {res.baseline_value !== null ? `${res.baseline_value}` : '—'}
                              </span>
                            </div>
                            <div>
                              <span className="text-[10px] font-mono text-slate-400 block">Simulated</span>
                              <span className="font-mono font-bold text-cyan-300">
                                {res.simulated_value}
                              </span>
                            </div>
                            <div>
                              <span className="text-[10px] font-mono text-slate-400 block">Scenario Delta</span>
                              <span className={`font-mono font-bold ${deltaColor}`}>
                                {isPositive ? `+${res.delta_value}` : res.delta_value}
                                {res.delta_percent !== null && ` (${isPositive ? `+` : ''}${res.delta_percent}%)`}
                              </span>
                            </div>
                          </div>

                          <div className="pt-1 text-[10px] font-mono text-slate-500 bg-[#0A111A] p-1.5 rounded-sm border border-white/[0.03]">
                            <span className="text-slate-400">Formula: </span>
                            {res.formula}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>

            {/* ── RIGHT PANE: Assumptions, Baseline & Provenance (3 Cols) ─────── */}
            <div className="lg:col-span-3 bg-[#0A111A] border border-white/[0.08] rounded-sm p-5 space-y-4 text-xs">
              <div className="flex items-center gap-2 pb-3 border-b border-white/[0.06] font-semibold text-white">
                <Lock size={15} className="text-emerald-400" />
                <span>Strict Provenance Rules</span>
              </div>

              {/* Baseline Citation Card */}
              <div className="p-3 rounded-sm bg-[#0E1722] border border-white/[0.06] space-y-1.5">
                <div className="flex items-center gap-1.5 text-emerald-400 text-[11px] font-semibold">
                  <FileText size={13} />
                  <span>Baseline Evidence Source</span>
                </div>
                <p className="text-slate-300 text-[11px] font-mono leading-relaxed">
                  {activeSimulation?.baseline_citation ||
                    'Walmart Inc. Form 10-K (FY2024), Item 8 Consolidated Statements of Income (Audited GAAP)'}
                </p>
                <div className="pt-1 text-[10px] font-mono text-emerald-400">
                  Tag: REAL_PUBLIC_DATA
                </div>
              </div>

              {/* Saved Scenarios for this Decision */}
              <div className="space-y-2 pt-2 border-t border-white/[0.06]">
                <div className="flex items-center gap-1.5 text-white font-semibold text-xs">
                  <Layers size={14} className="text-cyan-400" />
                  <span>Saved Decision Scenarios</span>
                </div>

                {savedSimulations.length === 0 ? (
                  <p className="text-[11px] text-slate-500">
                    No saved scenarios under this decision yet.
                  </p>
                ) : (
                  <div className="space-y-1.5 max-h-56 overflow-y-auto">
                    {savedSimulations.map((sim) => (
                      <div
                        key={sim.id}
                        onClick={() => handleSelectSaved(sim.id)}
                        className={`p-2.5 rounded-sm border cursor-pointer transition-colors flex items-center justify-between ${
                          activeSimulation?.id === sim.id
                            ? 'bg-cyan-500/10 border-cyan-500/40 text-white'
                            : 'bg-[#0E1722] border-white/[0.04] text-slate-300 hover:bg-[#121E2C]'
                        }`}
                      >
                        <div className="truncate pr-2">
                          <span className="font-semibold block truncate text-[11px]">{sim.name}</span>
                          <span className="text-[10px] font-mono text-slate-400">{sim.status}</span>
                        </div>
                        <button
                          type="button"
                          onClick={(e) => handleDeleteSaved(sim.id, e)}
                          className="text-slate-500 hover:text-rose-400 p-1"
                          title="Delete scenario"
                        >
                          <Trash2 size={12} />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Immutability & Safety Disclosures */}
              <div className="space-y-2 pt-2 border-t border-white/[0.06] text-slate-400 text-[11px] leading-relaxed">
                <div className="p-2.5 rounded-sm bg-[#0E1722] border border-white/[0.04] space-y-1">
                  <span className="text-white font-semibold block">Source Immutability</span>
                  <p>
                    Scenario calculations run in memory and can never mutate raw SEC 10-K filings or vector indexes.
                  </p>
                </div>

                <div className="p-2.5 rounded-sm bg-[#0E1722] border border-white/[0.04] space-y-1">
                  <span className="text-white font-semibold block">Zero Execution Side-Effects</span>
                  <p>
                    Decision support only. Simulation does not execute purchases or mutate external systems.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
