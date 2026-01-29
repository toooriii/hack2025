import { useState } from 'react';
import { PersonAvatar } from './components/PersonAvatar';
import { UserCard } from './components/UserCard';
import { mockUser } from './components/mockUser';
import './App.css';

function App() {
    const [fillPercentage, setFillPercentage] = useState(mockUser.fillPercentage);
    const [clientId, setClientId] = useState<string>('1');

    const handleClientIdChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const newClientId = e.target.value;
        setClientId(newClientId);

        const newFillPercentage = Math.floor(Math.random() * 100);
        setFillPercentage(newFillPercentage);
    };

    return (
        <div className="app-container">
            <div className="main-layout">
                <div className="app-header">
                    <h1>🏦 Система оценки доходов клиентов</h1>
                    <div className="client-id-selector">
                        <label htmlFor="clientId">ID клиента (1-1000):</label>
                        <input
                            id="clientId"
                            type="text"
                            placeholder="Введите ID клиента"
                            value={clientId}
                            onChange={handleClientIdChange}
                            className="client-id-input"
                        />
                    </div>
                </div>
                <div className="avatar-wrapper">
                    <PersonAvatar fillPercentage={fillPercentage} />
                </div>
                <div className="card-wrapper">
                    <UserCard
                        user={{
                            ...mockUser,
                            department: `ID: BA-2024-${clientId.padStart(4, '0')}`,
                        }}
                        clientId={clientId}
                        onFillPercentageChange={setFillPercentage}
                    />
                </div>
            </div>
        </div>
    );
}

export default App;