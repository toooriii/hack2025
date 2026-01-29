
import './PersonAvatar.css';

interface PersonAvatarProps {
    fillPercentage: number;
}

export function PersonAvatar({ fillPercentage }: PersonAvatarProps) {
    const emotion =
        fillPercentage >= 70 ? 'happy' :
            fillPercentage >= 40 ? 'neutral' :
                'sad';

    const getFillColor = (percentage: number): string => {
        if (percentage >= 70) return '#22c55e';
        if (percentage >= 40) return '#eab308';
        return '#ef4444';
    };

    const fillColor = getFillColor(fillPercentage);
    const fillHeight = fillPercentage;

    return (
        <div className="avatar-container">
            <div className="avatar-svg-wrapper">
                <svg viewBox="0 0 200 230" className="avatar-svg">
                    <defs>
                        <linearGradient id="fillGradient" x1="0%" y1="100%" x2="0%" y2="0%">
                            <stop offset="0%" stopColor={fillColor} stopOpacity="0.3" />
                            <stop offset="100%" stopColor={fillColor} stopOpacity="0.6" />
                        </linearGradient>

                        <clipPath id="personClip">
                            <circle cx="100" cy="60" r="35" />
                            <ellipse cx="100" cy="140" rx="45" ry="60" />
                            <ellipse cx="60" cy="130" rx="12" ry="40" transform="rotate(20 60 130)" />
                            <ellipse cx="140" cy="130" rx="12" ry="40" transform="rotate(-20 140 130)" />
                        </clipPath>
                    </defs>

                    <g>
                        <ellipse cx="100" cy="140" rx="45" ry="60" fill="white" stroke="black" strokeWidth="3" />
                        <ellipse cx="60" cy="130" rx="12" ry="40" transform="rotate(20 60 130)"
                                 fill="white" stroke="black" strokeWidth="3" />
                        <ellipse cx="140" cy="130" rx="12" ry="40" transform="rotate(-20 140 130)"
                                 fill="white" stroke="black" strokeWidth="3" />
                        <circle cx="100" cy="60" r="35" fill="white" stroke="black" strokeWidth="3" />
                    </g>

                    <rect
                        x="0"
                        y={240 - (fillHeight * 2.4)}
                        width="200"
                        height={fillHeight * 2.4}
                        fill="url(#fillGradient)"
                        clipPath="url(#personClip)"
                    />

                    <g>
                        <circle cx="88" cy="55" r="3" fill="black" />
                        <circle cx="112" cy="55" r="3" fill="black" />

                        {emotion === 'happy' && (
                            <path d="M 85 68 Q 100 78 115 68" stroke="black" strokeWidth="3" fill="none" strokeLinecap="round" />
                        )}
                        {emotion === 'neutral' && (
                            <line x1="85" y1="70" x2="115" y2="70" stroke="black" strokeWidth="3" strokeLinecap="round" />
                        )}
                        {emotion === 'sad' && (
                            <path d="M 85 75 Q 100 65 115 75" stroke="black" strokeWidth="3" fill="none" strokeLinecap="round" />
                        )}
                    </g>

                    <text
                        x="100"
                        y="190"
                        textAnchor="middle"
                        style={{
                            fontSize: '20px',
                            fontWeight: 'bold',
                            fill: fillPercentage > 50 ? 'white' : 'black',
                            textShadow: '0 0 4px rgba(0,0,0,0.3)'
                        }}
                    >
                        {fillPercentage}%
                    </text>
                </svg>
            </div>

            <div className="avatar-status">
                {emotion === 'happy' && (
                    <div className="status-badge status-happy">
                        <span className="status-dot"></span>
                        <span>Рекомендован</span>
                    </div>
                )}
                {emotion === 'neutral' && (
                    <div className="status-badge status-neutral">
                        <span className="status-dot"></span>
                        <span>Сомнительный</span>
                    </div>
                )}
                {emotion === 'sad' && (
                    <div className="status-badge status-sad">
                        <span className="status-dot"></span>
                        <span>Не рекомендован</span>
                    </div>
                )}
            </div>
        </div>
    );
}