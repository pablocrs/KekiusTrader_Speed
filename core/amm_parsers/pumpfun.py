"""
Pump.fun Bonding Curve Parser
Parses Pump.fun bonding curve account data to extract virtual reserves
"""
from typing import Dict, Optional
from loguru import logger
import struct

class PumpfunParser:
    """
    Parser for Pump.fun bonding curve accounts
    
    Pump.fun uses a bonding curve model with virtual reserves
    """
    
    # Pump.fun program ID
    PROGRAM_ID = "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P"
    
    @staticmethod
    def parse_bonding_curve(account_data: bytes) -> Optional[Dict]:
        """
        Parse Pump.fun bonding curve account data
        
        Args:
            account_data: Raw account data bytes
            
        Returns:
            Dict with virtual_sol_reserves, virtual_token_reserves, or None
        """
        try:
            if len(account_data) < 100:  # Minimum expected size
                logger.warning("Account data too small for Pump.fun bonding curve")
                return None
            
            # Pump.fun bonding curve layout (approximate)
            # This needs to be verified against actual program structure
            
            try:
                # Virtual reserves (these offsets are approximate)
                virtual_token_reserves = struct.unpack('<Q', account_data[8:16])[0]
                virtual_sol_reserves = struct.unpack('<Q', account_data[16:24])[0]
                real_sol_reserves = struct.unpack('<Q', account_data[24:32])[0]
                real_token_reserves = struct.unpack('<Q', account_data[32:40])[0]
                
                # Pump.fun uses a constant product formula with virtual reserves
                # Price = virtual_sol_reserves / virtual_token_reserves
                
                return {
                    "virtual_token_reserves": virtual_token_reserves,
                    "virtual_sol_reserves": virtual_sol_reserves,
                    "real_token_reserves": real_token_reserves,
                    "real_sol_reserves": real_sol_reserves,
                    "type": "pumpfun"
                }
            except struct.error as e:
                logger.error(f"Struct unpack error: {e}")
                return None
                
        except Exception as e:
            logger.error(f"Error parsing Pump.fun bonding curve: {e}")
            return None
    
    @staticmethod
    def is_pumpfun_pool(program_id: str) -> bool:
        """Check if account belongs to Pump.fun program"""
        return program_id == PumpfunParser.PROGRAM_ID
