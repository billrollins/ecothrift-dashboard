import { useEffect, useState } from 'react';
import {
  markStationOff,
  PHONE_STATION_EVENT,
  PHONE_STATION_KEY,
  readPhoneStation,
  startTicker,
  stationTick,
} from '../../printing/phonePrintStation';

/**
 * Print for phones, running: on any Dash page of a computer that has it on (Settings > Printing), it asks Dash every
 * few seconds and prints what phones sent here. Draws nothing.
 */
export function PhonePrintStationRunner() {
  const [on, setOn] = useState(() => readPhoneStation().on);

  useEffect(() => {
    const read = (event?: Event) => {
      if (event instanceof StorageEvent && event.key !== PHONE_STATION_KEY) return;
      setOn(readPhoneStation().on);
    };
    window.addEventListener(PHONE_STATION_EVENT, read);
    window.addEventListener('storage', read);
    return () => {
      window.removeEventListener(PHONE_STATION_EVENT, read);
      window.removeEventListener('storage', read);
    };
  }, []);

  useEffect(() => {
    if (!on) {
      markStationOff();
      return undefined;
    }
    void stationTick();
    return startTicker(() => void stationTick());
  }, [on]);

  return null;
}
