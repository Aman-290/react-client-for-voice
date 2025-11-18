"use client";

import { useCallback, useState } from 'react';
import { AnimatePresence, type AnimationDefinition, motion } from 'motion/react';
import type { AppConfig } from '@/app-config';
import { SessionView } from '@/components/app/session-view';
import { WelcomeView } from '@/components/app/welcome-view';
import { useConnection } from '@/hooks/useConnection';

const MotionWelcomeView = motion.create(WelcomeView);
const MotionSessionView = motion.create(SessionView);

const VIEW_MOTION_PROPS = {
  variants: {
    visible: {
      opacity: 1,
    },
    hidden: {
      opacity: 0,
    },
  },
  initial: 'hidden',
  animate: 'visible',
  exit: 'hidden',
  transition: {
    duration: 0.5,
    ease: 'linear',
  },
};

interface ViewControllerProps {
  appConfig: AppConfig;
}

export function ViewController({ appConfig }: ViewControllerProps) {
  const { isConnectionActive, connect, onDisconnectTransitionComplete, setConnectionDetails } =
    useConnection();

  const [roomName, setRoomName] = useState('');
  const [participantIdentity, setParticipantIdentity] = useState('');

  const handleAnimationComplete = useCallback(
    (definition: AnimationDefinition) => {
      // manually end the session when the exit animation completes
      if (definition === 'hidden') {
        onDisconnectTransitionComplete();
      }
    },
    [onDisconnectTransitionComplete]
  );

  const handleStartCall = () => {
    setConnectionDetails(roomName, participantIdentity);
    connect();
  };

  return (
    <AnimatePresence mode="wait">
      {/* Welcome view */}
      {!isConnectionActive && (
        <MotionWelcomeView
          key="welcome"
          {...VIEW_MOTION_PROPS}
          startButtonText={appConfig.startButtonText}
          onStartCall={handleStartCall}
          roomName={roomName}
          participantIdentity={participantIdentity}
          onRoomNameChange={setRoomName}
          onParticipantIdentityChange={setParticipantIdentity}
        />
      )}
      {/* Session view */}
      {isConnectionActive && (
        <MotionSessionView
          key="session-view"
          {...VIEW_MOTION_PROPS}
          appConfig={appConfig}
          onAnimationComplete={handleAnimationComplete}
        />
      )}
    </AnimatePresence>
  );
}
