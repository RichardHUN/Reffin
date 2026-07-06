using Microsoft.EntityFrameworkCore;
using Reffin.Models;

namespace Reffin.Data.Repositories
{
    public interface IUserRepository
    {
        Task<UserEntity?> GetUserByIdAsync(Guid userId);
        Task<UserEntity?> GetUserByUsernameAsync(string username);
        Task<IEnumerable<UserEntity>> GetAllUsersAsync();
        Task<UserEntity> CreateUserAsync(User user);
        Task<UserEntity> UpdateUserAsync(User user);
        Task DeleteUserAsync(Guid userId);
        Task<bool> UserExistsAsync(Guid userId);
    }

    public class UserRepository : IUserRepository
    {
        private readonly ApplicationDbContext _context;

        public UserRepository(ApplicationDbContext context)
        {
            _context = context;
        }

        public async Task<UserEntity?> GetUserByIdAsync(Guid userId)
        {
            return await _context.Users.FirstOrDefaultAsync(u => u.UserId == userId);
        }

        public async Task<UserEntity?> GetUserByUsernameAsync(string username)
        {
            return await _context.Users.FirstOrDefaultAsync(u => u.Username == username);
        }

        public async Task<IEnumerable<UserEntity>> GetAllUsersAsync()
        {
            return await _context.Users.ToListAsync();
        }

        public async Task<UserEntity> CreateUserAsync(User user)
        {
            UserEntity userEntity = UserEntity.of(user);
            _context.Users.Add(userEntity);
            await _context.SaveChangesAsync();
            return userEntity;
        }

        public async Task<UserEntity> UpdateUserAsync(User user)
        {
            var existingUser = await GetUserByIdAsync(user.UserId);

            if (existingUser == null)
            {
                throw new InvalidOperationException($"User with ID {user.UserId} not found.");
            }

            existingUser.Username = user.Username;
            existingUser.HashedPassword = user.HashedPassword;

            _context.Users.Update(existingUser);
            await _context.SaveChangesAsync();
            return existingUser;
        }

        public async Task DeleteUserAsync(Guid userId)
        {
            var user = await GetUserByIdAsync(userId);
            if (user != null)
            {
                _context.Users.Remove(user);
                await _context.SaveChangesAsync();
            }
        }

        public async Task<bool> UserExistsAsync(Guid userId)
        {
            return await _context.Users.AnyAsync(u => u.UserId == userId);
        }
    }
}
