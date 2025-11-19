import React from 'react';
import {
    LineChart,
    Line,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend,
    ResponsiveContainer
} from 'recharts';

export const FinancialChart = ({ data }) => {
    return (
        <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis 
                    dataKey="month"
                    tickFormatter={(value) => {
                        const date = new Date(value);
                        return date.toLocaleDateString('default', { month: 'short', year: '2-digit' });
                    }}
                />
                <YAxis />
                <Tooltip 
                    formatter={(value) => [`${value.toLocaleString()} PLN`]}
                    labelFormatter={(label) => {
                        const date = new Date(label);
                        return date.toLocaleDateString('default', { month: 'long', year: 'numeric' });
                    }}
                />
                <Legend />
                <Line 
                    type="monotone" 
                    dataKey="income" 
                    stroke="#10B981" 
                    name="Income"
                    strokeWidth={2}
                />
                <Line 
                    type="monotone" 
                    dataKey="expenses" 
                    stroke="#EF4444" 
                    name="Expenses"
                    strokeWidth={2}
                />
                <Line 
                    type="monotone" 
                    dataKey="profit" 
                    stroke="#6366F1" 
                    name="Profit/Loss"
                    strokeWidth={2}
                />
            </LineChart>
        </ResponsiveContainer>
    );
};