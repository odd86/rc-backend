import random

import app.repositories.company_repo as company_repo
from app.config import config
from app.helpers.generators import NorwegianFunnyCompanyNameGen
from app.helpers.modal_helpers import to_dict
from app.schemas.job_schema import JobUnits


class Company:
    company_id: str
    owner_id: str
    name: str
    xp: int
    level: int
    reputation: int
    total_distance: int
    total_time_worked: int
    jobs_completed: int
    money_earned: int
    money_spent: int
    money: int
    created_at: str
    updated_at: str
    deleted: bool

    async def create_company(self, owner_id):
        silly_wight = random.uniform(0, 1)
        seed = random.randint(0, 100000000000)
        self.owner_id = owner_id
        self.name = NorwegianFunnyCompanyNameGen(seed=seed, silly_weight=silly_wight).generate()
        self.xp = 0
        self.level = 0
        self.reputation = 50
        self.total_distance = 0
        self.total_time_worked = 0
        self.jobs_completed = 0
        self.money_earned = 0
        self.money_spent = 0
        self.money = 0  # Starting money
        self.created_at = config.get_datetime_now_as_string()
        self.updated_at = config.get_datetime_now_as_string()
        self.deleted = False
        self.deleted = False
        company = await company_repo.create_company(to_dict(self))
        self.company_id = str(company['company_id'])
        return self

    async def save(self):
        self.updated_at = config.get_datetime_now_as_string()
        await company_repo.update_company(self.company_id, to_dict(self))

    async def get_user_company(self, owner_id):
        company_doc = await company_repo.find_by_owner_id(owner_id)
        if company_doc:
            self.company_id = str(company_doc.get('company_id'))
            self.owner_id = company_doc.get('owner_id')
            self.name = company_doc.get('name')
            self.xp = company_doc.get('xp')
            self.level = company_doc.get('level')
            self.reputation = company_doc.get('reputation')
            self.total_distance = company_doc.get('total_distance')
            self.total_time_worked = company_doc.get('total_time')
            self.jobs_completed = company_doc.get('jobs_completed')
            self.money_earned = company_doc.get('money_earned')
            self.money_spent = company_doc.get('money_spent')
            self.money = company_doc.get('money')
            self.created_at = company_doc.get('created_at')
            self.updated_at = company_doc.get('updated_at')
            self.deleted = company_doc.get('deleted')
            return self
        return None

    async def update_stats(self, unit_type: JobUnits, units: int, reward: int, xp: int, reputation: int = 0):
        if unit_type == JobUnits.DISTANCE:
            self.total_distance += units
        elif unit_type == JobUnits.TIME:
            self.total_time_worked += units
        self.jobs_completed += 1
        self.money_earned += reward
        self.money += reward
        self.xp += xp
        # reputation is min 1 and max 100
        self.reputation += reputation
        self.reputation = max(1, min(100, self.reputation))

        # Level up for every 100 XP * (current level + 1)
        while self.xp >= 10_000 * (self.level + 1):
            self.xp -= 10_000 * (self.level + 1)
            self.level += 1
        await self.save()
