"""Adapter lookup registry mapping every configured source_id to its own module."""
from __future__ import annotations

from app.govt.adapters.ap_gov import APGovAdapter
from app.govt.adapters.ap_sachivalayam import APSachivalayamAdapter
from app.govt.adapters.ap_slprb import APSLPRBAdapter
from app.govt.adapters.aphc import APHCAdapter
from app.govt.adapters.appsc import APPSCAdapter
from app.govt.adapters.barc import BARCAdapter
from app.govt.adapters.base import GovtAdapter
from app.govt.adapters.bel import BELAdapter
from app.govt.adapters.crpf import CRPFAdapter
from app.govt.adapters.drdo import DRDOAdapter
from app.govt.adapters.ecil import ECILAdapter
from app.govt.adapters.employment_news import EmploymentNewsAdapter
from app.govt.adapters.epfo import EPFOAdapter
from app.govt.adapters.esic import ESICAdapter
from app.govt.adapters.fci import FCIAdapter
from app.govt.adapters.gail import GAILAdapter
from app.govt.adapters.hpcl import HPCLAdapter
from app.govt.adapters.ibps import IBPSAdapter
from app.govt.adapters.india_post import IndiaPostAdapter
from app.govt.adapters.indian_airforce import IndianAirForceAdapter
from app.govt.adapters.indian_army import IndianArmyAdapter
from app.govt.adapters.indian_navy import IndianNavyAdapter
from app.govt.adapters.isro import ISROAdapter
from app.govt.adapters.itbp import ITBPAdapter
from app.govt.adapters.lic import LICAdapter
from app.govt.adapters.nabard import NABARDAdapter
from app.govt.adapters.ncs import NCSAdapter
from app.govt.adapters.nic import NICAdapter
from app.govt.adapters.nielit import NIELITAdapter
from app.govt.adapters.npcil import NPCILAdapter
from app.govt.adapters.powergrid import POWERGRIDAdapter
from app.govt.adapters.rbi import RBIAdapter
from app.govt.adapters.rrb_apply import RRBApplyAdapter
from app.govt.adapters.rrcb import RRCBAdapter
from app.govt.adapters.sbi import SBIAdapter
from app.govt.adapters.sebi import SEBIAdapter
from app.govt.adapters.sidbi import SIDBIAdapter
from app.govt.adapters.ssc import SSCAdapter
from app.govt.adapters.upsc import UPSCAdapter
from app.govt.domain.entities import SourceConfig

ADAPTER_CLASSES: dict[str, type[GovtAdapter]] = {
    "appsc": APPSCAdapter,
    "ap_slprb": APSLPRBAdapter,
    "aphc": APHCAdapter,
    "ap_gov": APGovAdapter,
    "ap_sachivalayam": APSachivalayamAdapter,
    "upsc": UPSCAdapter,
    "ssc": SSCAdapter,
    "rrcb": RRCBAdapter,
    "rrb_apply": RRBApplyAdapter,
    "ncs": NCSAdapter,
    "employment_news": EmploymentNewsAdapter,
    "ibps": IBPSAdapter,
    "sbi": SBIAdapter,
    "rbi": RBIAdapter,
    "sebi": SEBIAdapter,
    "nabard": NABARDAdapter,
    "sidbi": SIDBIAdapter,
    "indian_army": IndianArmyAdapter,
    "indian_navy": IndianNavyAdapter,
    "indian_airforce": IndianAirForceAdapter,
    "itbp": ITBPAdapter,
    "crpf": CRPFAdapter,
    "isro": ISROAdapter,
    "drdo": DRDOAdapter,
    "barc": BARCAdapter,
    "nielit": NIELITAdapter,
    "powergrid": POWERGRIDAdapter,
    "npcil": NPCILAdapter,
    "gail": GAILAdapter,
    "hpcl": HPCLAdapter,
    "ecil": ECILAdapter,
    "bel": BELAdapter,
    "nic": NICAdapter,
    "india_post": IndiaPostAdapter,
    "esic": ESICAdapter,
    "fci": FCIAdapter,
    "lic": LICAdapter,
    "epfo": EPFOAdapter,
}


def build_adapter(config: SourceConfig) -> GovtAdapter:
    cls = ADAPTER_CLASSES.get(config.id)
    if cls is None:
        raise KeyError(f"No adapter registered for govt source '{config.id}'")
    return cls(config)
