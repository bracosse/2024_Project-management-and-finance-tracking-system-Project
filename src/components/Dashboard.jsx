import React, { useState, useEffect } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

const Dashboard = () => {
    const [dashboardData, setDashboardData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        const fetchDashboardData = async () => {
            setLoading(true);
            try {
                const response = await fetch('/api/dashboard-data');
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                const data = await response.json();
                console.log(data) // ADD THIS LINE
                setDashboardData(data);
                setLoading(false);
            } catch (e) {
                setError(e.message);
                setLoading(false);
            }
        };

        fetchDashboardData();
    }, []);

    if (loading) {
        return <p>Loading...</p>;
    }

    if (error) {
         return <p>Error: {error}</p>;
    }

     if (!dashboardData) {
        return <p>No data available.</p>;
    }

    return (
        <div>
            <h2>Financial Overview</h2>
            <p><strong>Total Income:</strong> {dashboardData.total_income} PLN</p>
            <p><strong>Total Expenses:</strong> {dashboardData.total_expenses} PLN</p>
            <p><strong>Profit/Loss:</strong> {dashboardData.profit_loss} PLN</p>

             <h2>Monthly Income/Expense Chart</h2>
             <ResponsiveContainer width="100%" height={300}>
            <BarChart
                data={dashboardData.monthly_data}
                margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
            >
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="month" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Bar dataKey="income" fill="#82ca9d" />
                <Bar dataKey="expenses" fill="#8884d8" />
                <Bar dataKey="profit" fill="#ffc658" />
            </BarChart>
             </ResponsiveContainer>


             <h2>Upcoming Payments</h2>
            <table className="table">
                <thead>
                    <tr>
                        <th>Type</th>
                        <th>Project</th>
                        <th>Date</th>
                        <th>Amount</th>
                    </tr>
                </thead>
                <tbody>
                    {dashboardData.upcoming_payments.map((payment, index) => (
                        <tr key={index}>
                            <td>{payment.type}</td>
                            <td>{payment.project_name}</td>
                            <td>{payment.date}</td>
                            <td>{payment.amount} {payment.currency}</td>
                         </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
};

export default Dashboard;