'use client';

import React, { useState } from "react";

interface Tab {
  id: string;
  label: string;
  content: React.ReactNode;
}

interface TabsProps {
  tabs: Tab[];
  defaultTab?: string;
}

export function Tabs({ tabs, defaultTab }: TabsProps) {
  const [active, setActive] = useState(defaultTab || tabs[0]?.id || '');
  const activeTab = tabs.find(t => t.id === active);

  return (
    <div>
      <div className="flex items-center gap-0 overflow-x-auto border-b border-white/[0.08]">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActive(tab.id)}
            className={`px-4 py-2.5 text-xs font-medium whitespace-nowrap transition-colors relative ${
              active === tab.id
                ? 'text-cyan-400'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            {tab.label}
            {active === tab.id && (
              <span className="absolute bottom-0 left-0 right-0 h-[2px] bg-cyan-400" />
            )}
          </button>
        ))}
      </div>
      <div className="pt-4">
        {activeTab?.content}
      </div>
    </div>
  );
}
